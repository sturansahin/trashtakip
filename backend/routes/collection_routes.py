"""
Akıllı Belediye – Collection Routes
Çöp toplama verileri
"""
from flask import Blueprint, request, jsonify, g
from app import db
from models.collection import Collection
from models.assignment import Assignment
from routes.auth_routes import jwt_required, role_required

collection_bp = Blueprint('collections', __name__)


@collection_bp.route('', methods=['POST'])
@jwt_required
def create_collection():
    """Çöp toplama kaydı oluştur."""
    if g.user_role == 'viewer':
        return jsonify({'success': False, 'error': {'code': 'FORBIDDEN', 'message': 'Yetersiz yetki'}}), 403
    data = request.get_json()
    if not data:
        return jsonify({'success': False, 'error': {'code': 'BAD_REQUEST', 'message': 'JSON body gerekli'}}), 400
    assignment_id = data.get('assignment_id')
    weight = data.get('collected_weight')
    if not assignment_id:
        return jsonify({'success': False, 'error': {'code': 'VALIDATION_ERROR', 'message': 'assignment_id zorunlu'}}), 400
    if not weight or float(weight) <= 0:
        return jsonify({'success': False, 'error': {'code': 'VALIDATION_ERROR', 'message': 'Ağırlık pozitif olmalı'}}), 400
    assignment = Assignment.query.get_or_404(assignment_id)
    # Driver kısıtı
    if g.user_role == 'driver':
        if not g.driver_id or assignment.driver_id != g.driver_id:
            return jsonify({'success': False, 'error': {'code': 'FORBIDDEN', 'message': 'Sadece kendi atamanıza kayıt girebilirsiniz'}}), 403
    collection = Collection(
        assignment_id=assignment_id,
        collected_weight=float(weight),
        recorded_by=g.user_id
    )
    db.session.add(collection)
    db.session.commit()
    return jsonify({
        'success': True,
        'data': collection.to_dict(),
        'message': 'Toplama kaydı eklendi'
    }), 201


@collection_bp.route('', methods=['GET'])
@jwt_required
def get_collections():
    """Toplama kayıtlarını listele."""
    assignment_id = request.args.get('assignment_id')
    query = Collection.query
    if assignment_id:
        query = query.filter_by(assignment_id=int(assignment_id))
    if g.user_role == 'driver' and g.driver_id:
        query = query.join(Assignment).filter(Assignment.driver_id == g.driver_id)
    collections = query.order_by(Collection.collection_time.desc()).limit(100).all()
    return jsonify({'success': True, 'data': {'collections': [c.to_dict() for c in collections]}}), 200
