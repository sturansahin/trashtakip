"""
Akıllı Belediye – Report Routes
Dashboard metrikleri, raporlar, şoför paneli
"""
from datetime import date, timedelta
from flask import Blueprint, request, jsonify, g
from routes.auth_routes import jwt_required, role_required
from services.analytics_service import (
    get_dashboard_stats, get_daily_collections,
    get_district_stats, get_report_summary
)
from models.assignment import Assignment
from models.collection import Collection

report_bp = Blueprint('reports', __name__)


@report_bp.route('/dashboard/stats', methods=['GET'])
@jwt_required
def dashboard_stats():
    stats = get_dashboard_stats()
    return jsonify({'success': True, 'data': stats}), 200


@report_bp.route('/dashboard/collections/daily', methods=['GET'])
@jwt_required
def daily_collections():
    days = min(int(request.args.get('days', 30)), 90)
    data = get_daily_collections(days)
    return jsonify({'success': True, 'data': {'collections': data}}), 200


@report_bp.route('/dashboard/districts', methods=['GET'])
@jwt_required
def district_stats():
    data = get_district_stats()
    return jsonify({'success': True, 'data': {'districts': data}}), 200


@report_bp.route('/summary', methods=['GET'])
@jwt_required
def report_summary():
    from_date = request.args.get('from')
    to_date = request.args.get('to')
    try:
        if from_date:
            from_date = date.fromisoformat(from_date)
        if to_date:
            to_date = date.fromisoformat(to_date)
    except ValueError:
        return jsonify({'success': False, 'error': {'code': 'VALIDATION_ERROR', 'message': 'Geçersiz tarih formatı (YYYY-MM-DD)'}}), 400
    data = get_report_summary(from_date, to_date)
    return jsonify({'success': True, 'data': data}), 200


@report_bp.route('/driver/today', methods=['GET'])
@jwt_required
def driver_today():
    """Şoförün bugünkü ataması."""
    if g.user_role != 'driver' or not g.driver_id:
        return jsonify({'success': False, 'error': {'code': 'FORBIDDEN', 'message': 'Sadece şoförler erişebilir'}}), 403
    today = date.today()
    assignment = Assignment.query.filter_by(
        driver_id=g.driver_id, assignment_date=today
    ).first()
    if not assignment:
        return jsonify({'success': True, 'data': None, 'message': 'Bugün atanmış görev yok'}), 200
    collections = Collection.query.filter_by(assignment_id=assignment.assignment_id).all()
    result = assignment.to_dict()
    result['collections_today'] = [c.to_dict() for c in collections]
    if assignment.route:
        result['route']['coordinates'] = assignment.route.get_coordinates_list()
    return jsonify({'success': True, 'data': result}), 200


@report_bp.route('/driver/history', methods=['GET'])
@jwt_required
def driver_history():
    """Şoför geçmiş görevler."""
    if g.user_role != 'driver' or not g.driver_id:
        return jsonify({'success': False, 'error': {'code': 'FORBIDDEN', 'message': 'Sadece şoförler erişebilir'}}), 403
    days = min(int(request.args.get('days', 7)), 30)
    since = date.today() - timedelta(days=days)
    assignments = Assignment.query.filter(
        Assignment.driver_id == g.driver_id,
        Assignment.assignment_date >= since,
        Assignment.assignment_date < date.today()
    ).order_by(Assignment.assignment_date.desc()).all()
    result = []
    for a in assignments:
        d = a.to_dict(include_relations=True)
        total_weight = sum(c.collected_weight for c in a.collections.all())
        d['total_weight'] = round(total_weight, 1)
        result.append(d)
    return jsonify({'success': True, 'data': {'assignments': result}}), 200
