"""
Akıllı Belediye – Driver Routes
Şoför CRUD
"""
from flask import Blueprint, request, jsonify, g
from app import db
from models.driver import Driver
from models.assignment import Assignment
from routes.auth_routes import jwt_required, role_required
from services.assignment_service import (
    AssignmentRuleError,
    active_assignments_by_driver,
    enrich_driver_dict,
    error_payload,
    is_driver_available_for_assignment,
    parse_optional_assignment_date,
    sync_driver_statuses_from_assignments
)

driver_bp = Blueprint('drivers', __name__)


def _truthy(value):
    return str(value).lower() in ('1', 'true', 'yes')


def _parse_bool(value):
    if isinstance(value, bool):
        return value
    if isinstance(value, int) and value in (0, 1):
        return bool(value)
    normalized = str(value).strip().lower()
    if normalized in ('1', 'true', 'yes', 'on'):
        return True
    if normalized in ('0', 'false', 'no', 'off'):
        return False
    return None


@driver_bp.route('', methods=['GET'])
@jwt_required
def get_drivers():
    active = request.args.get('active')
    available_only = _truthy(request.args.get('available'))
    try:
        assignment_date = parse_optional_assignment_date(
            request.args.get('assignment_date') or request.args.get('date')
        )
    except AssignmentRuleError as exc:
        return jsonify(error_payload(exc)), exc.status_code

    if sync_driver_statuses_from_assignments():
        db.session.commit()

    query = Driver.query
    if active is not None:
        active_filter = _parse_bool(active)
        if active_filter is None:
            return jsonify({
                'success': False,
                'error': {'code': 'VALIDATION_ERROR', 'message': 'active true/false olmali'}
            }), 400
        query = query.filter_by(is_active=active_filter)
    drivers = query.order_by(Driver.driver_id).all()
    active_map = active_assignments_by_driver(assignment_date)
    if available_only:
        drivers = [
            driver for driver in drivers
            if is_driver_available_for_assignment(driver, assignment_date, active_map)
        ]
    return jsonify({
        'success': True,
        'data': {'drivers': [enrich_driver_dict(d, assignment_date, active_map) for d in drivers]}
    }), 200


@driver_bp.route('/<int:driver_id>', methods=['GET'])
@jwt_required
def get_driver(driver_id):
    driver = Driver.query.get_or_404(driver_id)
    try:
        assignment_date = parse_optional_assignment_date(
            request.args.get('assignment_date') or request.args.get('date')
        )
    except AssignmentRuleError as exc:
        return jsonify(error_payload(exc)), exc.status_code
    if sync_driver_statuses_from_assignments([driver_id]):
        db.session.commit()
    active_map = active_assignments_by_driver(assignment_date)
    return jsonify({'success': True, 'data': enrich_driver_dict(driver, assignment_date, active_map)}), 200


@driver_bp.route('', methods=['POST'])
@role_required('admin', 'operator')
def create_driver():
    data = request.get_json()
    if not data:
        return jsonify({'success': False, 'error': {'code': 'BAD_REQUEST', 'message': 'JSON body gerekli'}}), 400
    errors = []
    name = data.get('name', '').strip()
    phone = data.get('phone', '').strip()
    license_type = data.get('license_type', '').strip()
    if not name:
        errors.append('Ad zorunludur')
    if not phone:
        errors.append('Telefon zorunludur')
    elif Driver.query.filter_by(phone=phone).first():
        return jsonify({'success': False, 'error': {'code': 'CONFLICT', 'message': 'Bu telefon zaten kayıtlı'}}), 409
    if license_type not in ('B', 'C', 'CE', 'D'):
        errors.append('Geçerli ehliyet tipi: B, C, CE, D')
    if errors:
        return jsonify({'success': False, 'error': {'code': 'VALIDATION_ERROR', 'message': ', '.join(errors)}}), 400
    driver = Driver(name=name, phone=phone, license_type=license_type)
    db.session.add(driver)
    db.session.commit()
    return jsonify({'success': True, 'data': {'driver_id': driver.driver_id}, 'message': 'Şoför eklendi'}), 201


@driver_bp.route('/<int:driver_id>', methods=['PUT'])
@role_required('admin', 'operator')
def update_driver(driver_id):
    driver = Driver.query.get_or_404(driver_id)
    data = request.get_json()
    if not data:
        return jsonify({'success': False, 'error': {'code': 'BAD_REQUEST', 'message': 'JSON body gerekli'}}), 400
    if 'name' in data:
        driver.name = data['name'].strip()
    if 'phone' in data:
        new_phone = data['phone'].strip()
        if Driver.query.filter(Driver.phone == new_phone, Driver.driver_id != driver_id).first():
            return jsonify({'success': False, 'error': {'code': 'CONFLICT', 'message': 'Telefon zaten kayıtlı'}}), 409
        driver.phone = new_phone
    if 'license_type' in data and data['license_type'] in ('B', 'C', 'CE', 'D'):
        driver.license_type = data['license_type']
    if 'is_active' in data:
        new_active = _parse_bool(data['is_active'])
        if new_active is None:
            return jsonify({
                'success': False,
                'error': {'code': 'VALIDATION_ERROR', 'message': 'is_active true/false olmali'}
            }), 400
        if not new_active:
            active_assignment = Assignment.query.filter(
                Assignment.driver_id == driver_id,
                Assignment.status.in_(['pending', 'in_progress'])
            ).first()
            if active_assignment:
                return jsonify({
                    'success': False,
                    'error': {
                        'code': 'CONFLICT',
                        'message': 'Aktif atamasi olan sofor pasif yapilamaz'
                    }
                }), 409
        driver.is_active = new_active
        sync_driver_statuses_from_assignments([driver_id])
    db.session.commit()
    return jsonify({'success': True, 'data': driver.to_dict(), 'message': 'Şoför güncellendi'}), 200


@driver_bp.route('/<int:driver_id>', methods=['DELETE'])
@role_required('admin')
def delete_driver(driver_id):
    driver = Driver.query.get_or_404(driver_id)
    active = Assignment.query.filter(
        Assignment.driver_id == driver_id,
        Assignment.status.in_(['pending', 'in_progress'])
    ).first()
    if active:
        return jsonify({'success': False, 'error': {'code': 'CONFLICT', 'message': 'Aktif ataması olan şoför silinemez'}}), 409
    driver.is_active = False
    driver.status = 'inactive'
    db.session.commit()
    return jsonify({'success': True, 'message': 'Şoför pasif yapıldı'}), 200
