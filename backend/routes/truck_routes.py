"""
Akıllı Belediye – Truck Routes
Kamyon CRUD + pagination + filtreleme
"""
import logging
from flask import Blueprint, request, jsonify, g
from app import db
from models.truck import Truck
from models.assignment import Assignment
from routes.auth_routes import jwt_required, role_required

logger = logging.getLogger(__name__)
truck_bp = Blueprint('trucks', __name__)


@truck_bp.route('', methods=['GET'])
@jwt_required
def get_trucks():
    """Kamyon listesi."""
    status = request.args.get('status')
    page = int(request.args.get('page', 1))
    per_page = min(int(request.args.get('per_page', 20)), 100)
    query = Truck.query
    if status:
        query = query.filter_by(status=status)
    pagination = query.order_by(Truck.truck_id).paginate(page=page, per_page=per_page, error_out=False)
    return jsonify({
        'success': True,
        'data': {
            'trucks': [t.to_dict() for t in pagination.items],
            'total': pagination.total, 'page': page,
            'per_page': per_page, 'pages': pagination.pages,
            'has_next': pagination.has_next, 'has_prev': pagination.has_prev
        }
    }), 200


@truck_bp.route('/<int:truck_id>', methods=['GET'])
@jwt_required
def get_truck(truck_id):
    truck = Truck.query.get_or_404(truck_id)
    return jsonify({'success': True, 'data': truck.to_dict()}), 200


@truck_bp.route('', methods=['POST'])
@role_required('admin', 'operator')
def create_truck():
    data = request.get_json()
    if not data:
        return jsonify({'success': False, 'error': {'code': 'BAD_REQUEST', 'message': 'JSON body gerekli'}}), 400
    errors = []
    plate = data.get('plate', '').strip()
    model_name = data.get('model', '').strip()
    capacity = data.get('capacity')
    if not plate:
        errors.append('Plaka zorunludur')
    elif Truck.query.filter_by(plate=plate).first():
        return jsonify({'success': False, 'error': {'code': 'CONFLICT', 'message': 'Bu plaka zaten kayıtlı'}}), 409
    if not model_name:
        errors.append('Model zorunludur')
    if capacity is None:
        errors.append('Kapasite zorunludur')
    else:
        try:
            capacity = int(capacity)
            if capacity <= 0:
                errors.append('Kapasite pozitif olmalıdır')
        except (ValueError, TypeError):
            errors.append('Kapasite geçerli bir sayı olmalıdır')
    if errors:
        return jsonify({'success': False, 'error': {'code': 'VALIDATION_ERROR', 'message': ', '.join(errors)}}), 400
    status = data.get('status', 'idle')
    if status not in ('active', 'idle', 'maintenance', 'broken'):
        status = 'idle'
    truck = Truck(plate=plate, model=model_name, capacity=capacity, status=status)
    db.session.add(truck)
    db.session.commit()
    return jsonify({'success': True, 'data': {'truck_id': truck.truck_id}, 'message': 'Kamyon eklendi'}), 201


@truck_bp.route('/<int:truck_id>', methods=['PUT'])
@role_required('admin', 'operator')
def update_truck(truck_id):
    truck = Truck.query.get_or_404(truck_id)
    data = request.get_json()
    if not data:
        return jsonify({'success': False, 'error': {'code': 'BAD_REQUEST', 'message': 'JSON body gerekli'}}), 400
    if 'plate' in data:
        new_plate = data['plate'].strip()
        if Truck.query.filter(Truck.plate == new_plate, Truck.truck_id != truck_id).first():
            return jsonify({'success': False, 'error': {'code': 'CONFLICT', 'message': 'Plaka zaten kayıtlı'}}), 409
        truck.plate = new_plate
    if 'model' in data:
        truck.model = data['model'].strip()
    if 'capacity' in data:
        try:
            c = int(data['capacity'])
            if c > 0:
                truck.capacity = c
        except (ValueError, TypeError):
            pass
    if 'status' in data and data['status'] in ('active', 'idle', 'maintenance', 'broken'):
        truck.status = data['status']
    db.session.commit()
    return jsonify({'success': True, 'data': truck.to_dict(), 'message': 'Kamyon güncellendi'}), 200


@truck_bp.route('/<int:truck_id>', methods=['DELETE'])
@role_required('admin')
def delete_truck(truck_id):
    truck = Truck.query.get_or_404(truck_id)
    active = Assignment.query.filter(
        Assignment.truck_id == truck_id,
        Assignment.status.in_(['pending', 'in_progress'])
    ).first()
    if active:
        return jsonify({'success': False, 'error': {'code': 'CONFLICT', 'message': 'Aktif ataması olan kamyon silinemez'}}), 409
    db.session.delete(truck)
    db.session.commit()
    return jsonify({'success': True, 'message': 'Kamyon silindi'}), 200
