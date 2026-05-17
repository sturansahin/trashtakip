"""
Akilli Belediye - Assignment Routes
Atama yonetimi + is kurallari
"""
from flask import Blueprint, request, jsonify, g

from app import db
from models.assignment import Assignment
from routes.auth_routes import jwt_required, role_required
from services.assignment_service import (
    AssignmentRuleError,
    create_assignment_from_payload,
    error_payload,
    update_assignment_status
)

assignment_bp = Blueprint('assignments', __name__)


@assignment_bp.route('', methods=['GET'])
@jwt_required
def get_assignments():
    query = Assignment.query

    if g.user_role == 'driver':
        if not g.driver_id:
            return jsonify({'success': True, 'data': {'assignments': [], 'total': 0}}), 200
        query = query.filter_by(driver_id=g.driver_id)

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
            'total': pagination.total,
            'page': page,
            'per_page': per_page,
            'pages': pagination.pages,
            'has_next': pagination.has_next
        }
    }), 200


@assignment_bp.route('', methods=['POST'])
@role_required('admin', 'operator')
def create_assignment():
    data = request.get_json()
    if not data:
        return jsonify({
            'success': False,
            'error': {'code': 'BAD_REQUEST', 'message': 'JSON body gerekli'}
        }), 400

    try:
        assignment = create_assignment_from_payload(
            data,
            created_by=g.user_id,
            initial_status='in_progress'
        )
        db.session.commit()
    except AssignmentRuleError as exc:
        db.session.rollback()
        return jsonify(error_payload(exc)), exc.status_code

    return jsonify({
        'success': True,
        'data': assignment.to_dict(),
        'message': 'Atama olusturuldu ve baslatildi'
    }), 201


@assignment_bp.route('/<int:assignment_id>/status', methods=['PUT'])
@jwt_required
def update_status(assignment_id):
    assignment = Assignment.query.get_or_404(assignment_id)
    data = request.get_json()
    if not data or 'status' not in data:
        return jsonify({
            'success': False,
            'error': {'code': 'BAD_REQUEST', 'message': 'status alani gerekli'}
        }), 400

    new_status = data['status']
    valid = ('pending', 'in_progress', 'completed', 'cancelled')
    if new_status not in valid:
        return jsonify({
            'success': False,
            'error': {'code': 'VALIDATION_ERROR', 'message': f'Gecerli durumlar: {valid}'}
        }), 400

    if g.user_role == 'driver':
        if not g.driver_id or assignment.driver_id != g.driver_id:
            return jsonify({
                'success': False,
                'error': {
                    'code': 'FORBIDDEN',
                    'message': 'Sadece kendi atamanizi guncelleyebilirsiniz'
                }
            }), 403
        if new_status not in ('in_progress', 'completed'):
            return jsonify({
                'success': False,
                'error': {'code': 'FORBIDDEN', 'message': 'Sofor sadece baslatabilir veya bitirebilir'}
            }), 403
    elif g.user_role == 'viewer':
        return jsonify({
            'success': False,
            'error': {'code': 'FORBIDDEN', 'message': 'Yetersiz yetki'}
        }), 403

    try:
        update_assignment_status(assignment, new_status)
        db.session.commit()
    except AssignmentRuleError as exc:
        db.session.rollback()
        return jsonify(error_payload(exc)), exc.status_code

    return jsonify({
        'success': True,
        'data': assignment.to_dict(),
        'message': 'Durum guncellendi'
    }), 200
