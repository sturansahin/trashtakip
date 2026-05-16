"""
Akıllı Belediye – Assignment Routes
Atama yönetimi + iş kuralları
"""
from datetime import date, datetime
from flask import Blueprint, request, jsonify, g
from app import db
from models.assignment import Assignment
from models.truck import Truck
from models.driver import Driver
from models.route import Route
from routes.auth_routes import jwt_required, role_required

assignment_bp = Blueprint('assignments', __name__)


@assignment_bp.route('', methods=['GET'])
@jwt_required
def get_assignments():
    query = Assignment.query
    # Driver sadece kendi atamalarını görür
    if g.user_role == 'driver':
        if not g.driver_id:
            return jsonify({'success': True, 'data': {'assignments': [], 'total': 0}}), 200
        query = query.filter_by(driver_id=g.driver_id)
    # Filtreler
    date_filter = request.args.get('date')
    status = request.args.get('status')
    truck_id = request.args.get('truck_id')
    driver_id = request.args.get('driver_id')
    if date_filter:
        query = query.filter_by(assignment_date=date_filter)
    if status:
        query = query.filter_by(status=status)
    if truck_id:
        query = query.filter_by(truck_id=int(truck_id))
    if driver_id and g.user_role != 'driver':
        query = query.filter_by(driver_id=int(driver_id))
    page = int(request.args.get('page', 1))
    per_page = min(int(request.args.get('per_page', 20)), 100)
    pagination = query.order_by(Assignment.assignment_date.desc(), Assignment.assignment_id.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    return jsonify({
        'success': True,
        'data': {
            'assignments': [a.to_dict() for a in pagination.items],
            'total': pagination.total, 'page': page,
            'per_page': per_page, 'pages': pagination.pages,
            'has_next': pagination.has_next
        }
    }), 200


@assignment_bp.route('', methods=['POST'])
@role_required('admin', 'operator')
def create_assignment():
    data = request.get_json()
    if not data:
        return jsonify({'success': False, 'error': {'code': 'BAD_REQUEST', 'message': 'JSON body gerekli'}}), 400
    errors = []
    truck_id = data.get('truck_id')
    driver_id = data.get('driver_id')
    route_id = data.get('route_id')
    assignment_date = data.get('assignment_date')
    if not truck_id:
        errors.append('Kamyon ID zorunludur')
    if not driver_id:
        errors.append('Şoför ID zorunludur')
    if not route_id:
        errors.append('Rota ID zorunludur')
    if not assignment_date:
        errors.append('Tarih zorunludur')
    if errors:
        return jsonify({'success': False, 'error': {'code': 'VALIDATION_ERROR', 'message': ', '.join(errors)}}), 400
    # Varlık kontrolleri
    truck = Truck.query.get(truck_id)
    if not truck:
        return jsonify({'success': False, 'error': {'code': 'NOT_FOUND', 'message': 'Kamyon bulunamadı'}}), 404
    if truck.status in ('broken', 'maintenance'):
        return jsonify({'success': False, 'error': {'code': 'CONFLICT', 'message': f'Kamyon durumu: {truck.status}'}}), 409
    driver = Driver.query.get(driver_id)
    if not driver:
        return jsonify({'success': False, 'error': {'code': 'NOT_FOUND', 'message': 'Şoför bulunamadı'}}), 404
    if not driver.is_active:
        return jsonify({'success': False, 'error': {'code': 'CONFLICT', 'message': 'Şoför aktif değil'}}), 409
    if not Route.query.get(route_id):
        return jsonify({'success': False, 'error': {'code': 'NOT_FOUND', 'message': 'Rota bulunamadı'}}), 404
    # Aynı kamyon aynı güne iki kez atanamaz
    existing = Assignment.query.filter_by(truck_id=truck_id, assignment_date=assignment_date).first()
    if existing:
        return jsonify({'success': False, 'error': {'code': 'CONFLICT', 'message': 'Bu kamyon o tarihte zaten atanmış'}}), 409
    assignment = Assignment(
        truck_id=truck_id, driver_id=driver_id, route_id=route_id,
        assignment_date=assignment_date, status='pending', created_by=g.user_id
    )
    db.session.add(assignment)
    db.session.commit()
    return jsonify({'success': True, 'data': {'assignment_id': assignment.assignment_id}, 'message': 'Atama oluşturuldu'}), 201


@assignment_bp.route('/<int:assignment_id>/status', methods=['PUT'])
@jwt_required
def update_status(assignment_id):
    assignment = Assignment.query.get_or_404(assignment_id)
    data = request.get_json()
    if not data or 'status' not in data:
        return jsonify({'success': False, 'error': {'code': 'BAD_REQUEST', 'message': 'status alanı gerekli'}}), 400
    new_status = data['status']
    valid = ('pending', 'in_progress', 'completed', 'cancelled')
    if new_status not in valid:
        return jsonify({'success': False, 'error': {'code': 'VALIDATION_ERROR', 'message': f'Geçerli durumlar: {valid}'}}), 400
    # Driver kısıtı
    if g.user_role == 'driver':
        if not g.driver_id or assignment.driver_id != g.driver_id:
            return jsonify({'success': False, 'error': {'code': 'FORBIDDEN', 'message': 'Sadece kendi atamanızı güncelleyebilirsiniz'}}), 403
        if new_status not in ('in_progress', 'completed'):
            return jsonify({'success': False, 'error': {'code': 'FORBIDDEN', 'message': 'Şoför sadece başlatabilir veya bitirebilir'}}), 403
    elif g.user_role == 'viewer':
        return jsonify({'success': False, 'error': {'code': 'FORBIDDEN', 'message': 'Yetersiz yetki'}}), 403
    assignment.status = new_status
    # Kamyon durumunu da güncelle
    if new_status == 'in_progress':
        assignment.truck.status = 'active'
    elif new_status in ('completed', 'cancelled'):
        active_count = Assignment.query.filter(
            Assignment.truck_id == assignment.truck_id,
            Assignment.status == 'in_progress',
            Assignment.assignment_id != assignment_id
        ).count()
        if active_count == 0:
            assignment.truck.status = 'idle'
    db.session.commit()
    return jsonify({'success': True, 'data': assignment.to_dict(), 'message': 'Durum güncellendi'}), 200
