"""
Akilli Belediye - Route Routes
Rota yonetimi + ORS entegrasyonu
"""
from flask import Blueprint, request, jsonify, g

from app import db, limiter
from models.assignment import Assignment
from models.driver import Driver
from models.route import Route
from models.truck import Truck
from routes.auth_routes import jwt_required, role_required
from services.route_service import generate_route

route_bp = Blueprint('routes', __name__)


def _normalize_route_points(data, errors):
    points = data.get('points')
    if points is not None:
        if not isinstance(points, list) or len(points) < 2:
            errors.append('En az iki rota noktasi gerekli')
            return []
        raw_points = points
    else:
        start = data.get('start')
        end = data.get('end')
        if not start or len(start) != 2:
            errors.append('Baslangic koordinati [lat, lng] formatinda olmali')
        if not end or len(end) != 2:
            errors.append('Bitis koordinati [lat, lng] formatinda olmali')
        if errors:
            return []
        raw_points = [start, end]

    normalized = []
    for point in raw_points:
        if not isinstance(point, (list, tuple)) or len(point) != 2:
            errors.append('Tum rota noktalari [lat, lng] formatinda olmali')
            return []
        try:
            lat = float(point[0])
            lng = float(point[1])
        except (TypeError, ValueError):
            errors.append('Rota koordinatlari sayisal olmali')
            return []
        normalized.append([lat, lng])
    return normalized


def _validate_assignment(data, errors):
    truck_id = data.get('truck_id')
    driver_id = data.get('driver_id')
    assignment_date = data.get('assignment_date')

    if not truck_id:
        errors.append('Kamyon secin')
    if not driver_id:
        errors.append('Sofor secin')
    if not assignment_date:
        errors.append('Tarih secin')

    if errors:
        return None, None, None, None

    truck = Truck.query.get(truck_id)
    if not truck:
        errors.append('Kamyon bulunamadi')
    elif truck.status in ('broken', 'maintenance'):
        errors.append(f'Kamyon durumu uygun degil: {truck.status}')

    driver = Driver.query.get(driver_id)
    if not driver:
        errors.append('Sofor bulunamadi')
    elif not driver.is_active:
        errors.append('Sofor aktif degil')

    return truck, driver, truck_id, assignment_date


def _build_route(route_name, district, points, coordinates, distance_km):
    start = points[0]
    end = points[-1]
    return Route(
        route_name=route_name,
        district=district,
        estimated_distance=distance_km,
        start_lat=start[0],
        start_lng=start[1],
        end_lat=end[0],
        end_lng=end[1],
        coordinates=coordinates
    )


@route_bp.route('', methods=['GET'])
@jwt_required
def get_routes():
    district = request.args.get('district')
    query = Route.query
    if district:
        query = query.filter_by(district=district)
    routes = query.order_by(Route.route_id).all()
    return jsonify({
        'success': True,
        'data': {'routes': [r.to_dict(include_coordinates=True) for r in routes]}
    }), 200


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
    district = (data.get('district') or 'Harita').strip() or 'Harita'
    points = _normalize_route_points(data, errors)

    if not route_name:
        errors.append('Rota adi zorunludur')
    if errors:
        return jsonify({'success': False, 'error': {'code': 'VALIDATION_ERROR', 'message': ', '.join(errors)}}), 400

    try:
        coordinates, distance_km = generate_route(points[0], points[-1], points=points)
    except Exception as e:
        return jsonify({'success': False, 'error': {'code': 'EXTERNAL_ERROR', 'message': str(e)}}), 502

    route = _build_route(route_name, district, points, coordinates, distance_km)
    db.session.add(route)
    db.session.commit()
    return jsonify({
        'success': True,
        'data': route.to_dict(include_coordinates=True),
        'message': 'Rota olusturuldu'
    }), 201


@route_bp.route('/generate-and-assign', methods=['POST'])
@role_required('admin', 'operator')
@limiter.limit("10 per minute")
def generate_and_assign():
    data = request.get_json()
    if not data:
        return jsonify({'success': False, 'error': {'code': 'BAD_REQUEST', 'message': 'JSON body gerekli'}}), 400

    errors = []
    route_name = data.get('route_name', '').strip()
    district = (data.get('district') or 'Harita').strip() or 'Harita'
    points = _normalize_route_points(data, errors)
    _, _, truck_id, assignment_date = _validate_assignment(data, errors)
    driver_id = data.get('driver_id')

    if not route_name:
        errors.append('Rota adi zorunludur')
    if errors:
        return jsonify({'success': False, 'error': {'code': 'VALIDATION_ERROR', 'message': ', '.join(errors)}}), 400

    existing = Assignment.query.filter_by(
        truck_id=truck_id,
        assignment_date=assignment_date
    ).first()
    if existing and existing.status == 'completed':
        return jsonify({
            'success': False,
            'error': {'code': 'CONFLICT', 'message': 'Tamamlanmis atama degistirilemez'}
        }), 409

    try:
        coordinates, distance_km = generate_route(points[0], points[-1], points=points)
        route = _build_route(route_name, district, points, coordinates, distance_km)
        db.session.add(route)
        db.session.flush()

        if existing:
            existing.driver_id = driver_id
            existing.route_id = route.route_id
            if existing.status == 'cancelled':
                existing.status = 'pending'
            assignment = existing
            updated = True
        else:
            assignment = Assignment(
                truck_id=truck_id,
                driver_id=driver_id,
                route_id=route.route_id,
                assignment_date=assignment_date,
                status='pending',
                created_by=g.user_id
            )
            db.session.add(assignment)
            updated = False

        db.session.commit()
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': {'code': 'EXTERNAL_ERROR', 'message': str(e)}}), 502

    return jsonify({
        'success': True,
        'data': {
            'route': route.to_dict(include_coordinates=True),
            'assignment': assignment.to_dict(),
            'updated_existing_assignment': updated
        },
        'message': 'Rota araca atandi'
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
        return jsonify({'success': False, 'error': {'code': 'CONFLICT', 'message': 'Aktif atamasi olan rota silinemez'}}), 409
    db.session.delete(route)
    db.session.commit()
    return jsonify({'success': True, 'message': 'Rota silindi'}), 200
