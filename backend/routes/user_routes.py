"""
Akıllı Belediye – User Routes (Admin Only)
Kullanıcı CRUD, şifre sıfırlama, giriş geçmişi
"""
import logging
from flask import Blueprint, request, jsonify, g
from werkzeug.security import generate_password_hash
from app import db
from models.user import User, LoginHistory
from routes.auth_routes import role_required, jwt_required
from services.auth_service import validate_password, revoke_all_tokens

logger = logging.getLogger(__name__)
user_bp = Blueprint('users', __name__)


@user_bp.route('', methods=['GET'])
@role_required('admin')
def get_users():
    """Tüm kullanıcıları listele."""
    role = request.args.get('role')
    active = request.args.get('active')
    page = int(request.args.get('page', 1))
    per_page = min(int(request.args.get('per_page', 20)), 100)

    query = User.query
    if role:
        query = query.filter_by(role=role)
    if active is not None:
        query = query.filter_by(is_active=active.lower() == 'true')

    pagination = query.order_by(User.user_id).paginate(
        page=page, per_page=per_page, error_out=False
    )

    return jsonify({
        'success': True,
        'data': {
            'users': [u.to_dict() for u in pagination.items],
            'total': pagination.total,
            'page': page,
            'per_page': per_page,
            'pages': pagination.pages,
            'has_next': pagination.has_next,
            'has_prev': pagination.has_prev
        }
    }), 200


@user_bp.route('', methods=['POST'])
@role_required('admin')
def create_user():
    """Yeni kullanıcı oluştur."""
    data = request.get_json()
    if not data:
        return jsonify({
            'success': False,
            'error': {'code': 'BAD_REQUEST', 'message': 'JSON body gerekli'}
        }), 400

    # Validasyon
    errors = []
    username = data.get('username', '').strip()
    password = data.get('password', '')
    full_name = data.get('full_name', '').strip()
    email = data.get('email', '').strip() or None
    role = data.get('role', 'viewer')
    driver_id = data.get('driver_id')

    if not username or len(username) < 3:
        errors.append('Kullanıcı adı en az 3 karakter olmalı')
    elif User.query.filter_by(username=username).first():
        return jsonify({
            'success': False,
            'error': {'code': 'CONFLICT', 'message': 'Bu kullanıcı adı zaten kayıtlı'}
        }), 409

    if not full_name:
        errors.append('Ad soyad zorunludur')

    pwd_errors = validate_password(password, username)
    if pwd_errors:
        errors.extend(pwd_errors)

    if role not in ('admin', 'operator', 'driver', 'viewer'):
        errors.append('Geçersiz rol')

    if role == 'driver' and not driver_id:
        errors.append('Driver rolü için driver_id zorunludur')

    if email and User.query.filter_by(email=email).first():
        return jsonify({
            'success': False,
            'error': {'code': 'CONFLICT', 'message': 'Bu e-posta zaten kayıtlı'}
        }), 409

    if errors:
        return jsonify({
            'success': False,
            'error': {'code': 'VALIDATION_ERROR', 'message': ', '.join(errors)}
        }), 400

    user = User(
        username=username,
        password_hash=generate_password_hash(password, method='pbkdf2:sha256', salt_length=16),
        full_name=full_name,
        email=email,
        role=role,
        driver_id=driver_id if role == 'driver' else None,
        is_active=True
    )
    db.session.add(user)
    db.session.commit()

    logger.info(f"User created: {username} [{role}] by admin={g.user_id}")
    return jsonify({
        'success': True,
        'data': {'user_id': user.user_id},
        'message': 'Kullanıcı oluşturuldu'
    }), 201


@user_bp.route('/<int:user_id>', methods=['PUT'])
@role_required('admin')
def update_user(user_id):
    """Kullanıcı bilgilerini güncelle."""
    user = User.query.get_or_404(user_id)
    data = request.get_json()
    if not data:
        return jsonify({
            'success': False,
            'error': {'code': 'BAD_REQUEST', 'message': 'JSON body gerekli'}
        }), 400

    if 'full_name' in data:
        user.full_name = data['full_name'].strip()
    if 'email' in data:
        email = data['email'].strip() or None
        if email:
            existing = User.query.filter(User.email == email, User.user_id != user_id).first()
            if existing:
                return jsonify({
                    'success': False,
                    'error': {'code': 'CONFLICT', 'message': 'Bu e-posta zaten kayıtlı'}
                }), 409
        user.email = email
    if 'role' in data and data['role'] in ('admin', 'operator', 'driver', 'viewer'):
        user.role = data['role']
    if 'is_active' in data:
        user.is_active = bool(data['is_active'])
    if 'driver_id' in data:
        user.driver_id = data['driver_id']

    db.session.commit()
    logger.info(f"User updated: user_id={user_id} by admin={g.user_id}")
    return jsonify({
        'success': True,
        'data': user.to_dict(),
        'message': 'Kullanıcı güncellendi'
    }), 200


@user_bp.route('/<int:user_id>', methods=['DELETE'])
@role_required('admin')
def delete_user(user_id):
    """Kullanıcıyı sil. Admin kendini silemez."""
    if user_id == g.user_id:
        return jsonify({
            'success': False,
            'error': {'code': 'FORBIDDEN', 'message': 'Kendi hesabınızı silemezsiniz'}
        }), 403

    user = User.query.get_or_404(user_id)
    db.session.delete(user)
    db.session.commit()
    logger.info(f"User deleted: user_id={user_id} by admin={g.user_id}")
    return jsonify({'success': True, 'message': 'Kullanıcı silindi'}), 200


@user_bp.route('/<int:user_id>/reset-password', methods=['POST'])
@role_required('admin')
def reset_password(user_id):
    """Admin şifre sıfırlama."""
    user = User.query.get_or_404(user_id)
    data = request.get_json()
    new_password = data.get('new_password', '') if data else ''

    if not new_password:
        return jsonify({
            'success': False,
            'error': {'code': 'VALIDATION_ERROR', 'message': 'Yeni şifre gerekli'}
        }), 400

    pwd_errors = validate_password(new_password, user.username)
    if pwd_errors:
        return jsonify({
            'success': False,
            'error': {'code': 'VALIDATION_ERROR', 'message': ', '.join(pwd_errors)}
        }), 400

    user.password_hash = generate_password_hash(new_password, method='pbkdf2:sha256', salt_length=16)
    user.failed_login_attempts = 0
    user.locked_until = None
    db.session.commit()

    revoke_all_tokens(user_id)
    logger.info(f"Password reset: user_id={user_id} by admin={g.user_id}")
    return jsonify({'success': True, 'message': 'Şifre sıfırlandı'}), 200


@user_bp.route('/<int:user_id>/login-history', methods=['GET'])
@role_required('admin')
def get_login_history(user_id):
    """Kullanıcı giriş geçmişi."""
    page = int(request.args.get('page', 1))
    per_page = min(int(request.args.get('per_page', 20)), 100)

    pagination = LoginHistory.query.filter_by(user_id=user_id).order_by(
        LoginHistory.logged_at.desc()
    ).paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        'success': True,
        'data': {
            'history': [h.to_dict() for h in pagination.items],
            'total': pagination.total,
            'page': page,
            'per_page': per_page
        }
    }), 200
