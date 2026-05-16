"""
Akıllı Belediye – Route Routes
Rota yönetimi + ORS entegrasyonu
"""
from flask import Blueprint, request, jsonify, g
from app import db, limiter
from models.route import Route
from models.assignment import Assignment
from routes.auth_routes import jwt_required, role_required
from services.route_service import generate_route

route_bp = Blueprint('routes', __name__)


@route_bp.route('', methods=['GET'])
@jwt_required
def get_routes():
    district = request.args.get('district')
    query = Route.query
    if district:
        query = query.filter_by(district=district)
    routes = query.order_by(Route.route_id).all()
    return jsonify({'success': True, 'data': {'routes': [r.to_dict(include_coordinates=True) for r in routes]}}), 200


@route_bp.route('/<int:route_id>', methods=['GET'])
@jwt_required
def get_route(route_id):
    route = Route.query.get_or_404(route_id)
    return jsonify({'success': True, 'data': route.to_dict(include_coordinates=True)}), 200


@route_bp.route('/generate', methods=['POST'])
@role_required('admin', 'operator')
@limiter.limit("10 per minute")
def generate():
    data = request.get_json()
    if not data:
        return jsonify({'success': False, 'error': {'code': 'BAD_REQUEST', 'message': 'JSON body gerekli'}}), 400
    errors = []
    route_name = data.get('route_name', '').strip()
    district = data.get('district', '').strip()
    start = data.get('start')
    end = data.get('end')
    if not route_name:
        errors.append('Rota adı zorunludur')
    if not district:
        errors.append('İlçe zorunludur')
    if not start or len(start) != 2:
        errors.append('Başlangıç koordinatı [lat, lng] formatında olmalı')
    if not end or len(end) != 2:
        errors.append('Bitiş koordinatı [lat, lng] formatında olmalı')
    if errors:
        return jsonify({'success': False, 'error': {'code': 'VALIDATION_ERROR', 'message': ', '.join(errors)}}), 400
    try:
        coordinates, distance_km = generate_route(start, end)
    except Exception as e:
        return jsonify({'success': False, 'error': {'code': 'EXTERNAL_ERROR', 'message': str(e)}}), 502
    route = Route(
        route_name=route_name, district=district,
        estimated_distance=distance_km,
        start_lat=start[0], start_lng=start[1],
        end_lat=end[0], end_lng=end[1],
        coordinates=coordinates
    )
    db.session.add(route)
    db.session.commit()
    return jsonify({
        'success': True,
        'data': route.to_dict(include_coordinates=True),
        'message': 'Rota oluşturuldu'
    }), 201


@route_bp.route('/<int:route_id>', methods=['DELETE'])
@role_required('admin')
def delete_route(route_id):
    route = Route.query.get_or_404(route_id)
    active = Assignment.query.filter(
        Assignment.route_id == route_id,
        Assignment.status.in_(['pending', 'in_progress'])
    ).first()
    if active:
        return jsonify({'success': False, 'error': {'code': 'CONFLICT', 'message': 'Aktif ataması olan rota silinemez'}}), 409
    db.session.delete(route)
    db.session.commit()
    return jsonify({'success': True, 'message': 'Rota silindi'}), 200
