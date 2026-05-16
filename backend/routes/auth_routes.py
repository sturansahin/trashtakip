"""
Akıllı Belediye – Auth Routes
Login, logout, refresh, change-password + JWT decorators
"""
import jwt
import logging
from functools import wraps
from flask import Blueprint, request, jsonify, current_app, g
from werkzeug.security import generate_password_hash
from app import db, limiter
from models.user import User
from services.auth_service import (
    authenticate_user, refresh_access_token,
    revoke_all_tokens, validate_password
)

logger = logging.getLogger(__name__)
auth_bp = Blueprint('auth', __name__)


# ─────────────────────────────────────────────
# JWT Decorator'lar
# ─────────────────────────────────────────────

def jwt_required(f):
    """JWT token doğrulama decorator'ı."""
    @wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get('Authorization', '')
        token = auth_header.replace('Bearer ', '') if auth_header.startswith('Bearer ') else ''

        if not token:
            return jsonify({
                'success': False,
                'error': {'code': 'UNAUTHORIZED', 'message': 'Token gerekli'}
            }), 401

        try:
            payload = jwt.decode(
                token,
                current_app.config['JWT_SECRET_KEY'],
                algorithms=['HS256']
            )
            g.user_id = payload['sub']
            g.user_role = payload['role']
            g.driver_id = payload.get('driver_id')
            g.username = payload.get('username')
        except jwt.ExpiredSignatureError:
            return jsonify({
                'success': False,
                'error': {'code': 'TOKEN_EXPIRED', 'message': 'Token süresi dolmuş'}
            }), 401
        except jwt.InvalidTokenError:
            return jsonify({
                'success': False,
                'error': {'code': 'INVALID_TOKEN', 'message': 'Geçersiz token'}
            }), 401

        return f(*args, **kwargs)
    return decorated


def role_required(*roles):
    """Rol bazlı erişim kontrolü decorator'ı."""
    def decorator(f):
        @wraps(f)
        @jwt_required
        def decorated(*args, **kwargs):
            if g.user_role not in roles:
                logger.warning(
                    f"RBAC denied: user={g.username}, role={g.user_role}, "
                    f"required={roles}, endpoint={request.endpoint}"
                )
                return jsonify({
                    'success': False,
                    'error': {'code': 'FORBIDDEN', 'message': 'Yetersiz yetki'}
                }), 403
            return f(*args, **kwargs)
        return decorated
    return decorator


# ─────────────────────────────────────────────
# Auth Endpoint'leri
# ─────────────────────────────────────────────

@auth_bp.route('/login', methods=['POST'])
@limiter.limit("5 per minute")
def login():
    """Kullanıcı girişi."""
    data = request.get_json()
    if not data:
        return jsonify({
            'success': False,
            'error': {'code': 'BAD_REQUEST', 'message': 'JSON body gerekli'}
        }), 400

    username = data.get('username', '').strip()
    password = data.get('password', '')

    if not username or not password:
        return jsonify({
            'success': False,
            'error': {'code': 'VALIDATION_ERROR', 'message': 'Kullanıcı adı ve şifre zorunludur'}
        }), 400

    ip_address = request.headers.get('X-Real-IP', request.remote_addr)
    user_agent = request.headers.get('User-Agent', '')[:255]

    access_token, refresh_token, error = authenticate_user(
        username, password, ip_address, user_agent
    )

    if error:
        status_code = 423 if 'kilitli' in error else 401
        error_code = 'ACCOUNT_LOCKED' if status_code == 423 else 'INVALID_CREDENTIALS'
        return jsonify({
            'success': False,
            'error': {'code': error_code, 'message': error}
        }), status_code

    user = User.query.filter_by(username=username).first()
    return jsonify({
        'success': True,
        'data': {
            'access_token': access_token,
            'refresh_token': refresh_token,
            'expires_in': current_app.config.get('JWT_ACCESS_TOKEN_EXPIRES', 3600),
            'user': {
                'user_id': user.user_id,
                'full_name': user.full_name,
                'role': user.role,
                'driver_id': user.driver_id
            }
        }
    }), 200


@auth_bp.route('/refresh', methods=['POST'])
@limiter.limit("20 per minute")
def refresh():
    """Access token yenileme."""
    data = request.get_json()
    if not data or not data.get('refresh_token'):
        return jsonify({
            'success': False,
            'error': {'code': 'BAD_REQUEST', 'message': 'Refresh token gerekli'}
        }), 400

    access_token, new_refresh, error = refresh_access_token(data['refresh_token'])

    if error:
        return jsonify({
            'success': False,
            'error': {'code': 'INVALID_TOKEN', 'message': error}
        }), 401

    return jsonify({
        'success': True,
        'data': {
            'access_token': access_token,
            'refresh_token': new_refresh,
            'expires_in': current_app.config.get('JWT_ACCESS_TOKEN_EXPIRES', 3600)
        }
    }), 200


@auth_bp.route('/logout', methods=['POST'])
@jwt_required
def logout():
    """Oturumu kapat – tüm refresh token'ları iptal et."""
    revoke_all_tokens(g.user_id)
    logger.info(f"Logout: user_id={g.user_id}")
    return jsonify({'success': True, 'message': 'Oturum kapatıldı'}), 200


@auth_bp.route('/change-password', methods=['POST'])
@jwt_required
def change_password():
    """Kendi şifresini değiştir."""
    data = request.get_json()
    if not data:
        return jsonify({
            'success': False,
            'error': {'code': 'BAD_REQUEST', 'message': 'JSON body gerekli'}
        }), 400

    current_password = data.get('current_password', '')
    new_password = data.get('new_password', '')
    confirm_password = data.get('confirm_password', '')

    if not all([current_password, new_password, confirm_password]):
        return jsonify({
            'success': False,
            'error': {'code': 'VALIDATION_ERROR', 'message': 'Tüm alanlar zorunludur'}
        }), 400

    if new_password != confirm_password:
        return jsonify({
            'success': False,
            'error': {'code': 'VALIDATION_ERROR', 'message': 'Yeni şifreler eşleşmiyor'}
        }), 400

    user = User.query.get(g.user_id)
    from werkzeug.security import check_password_hash
    if not check_password_hash(user.password_hash, current_password):
        return jsonify({
            'success': False,
            'error': {'code': 'INVALID_CREDENTIALS', 'message': 'Mevcut şifre hatalı'}
        }), 401

    # Şifre politikası kontrolü
    pwd_errors = validate_password(new_password, user.username)
    if pwd_errors:
        return jsonify({
            'success': False,
            'error': {'code': 'VALIDATION_ERROR', 'message': ', '.join(pwd_errors)}
        }), 400

    user.password_hash = generate_password_hash(new_password, method='pbkdf2:sha256', salt_length=16)
    db.session.commit()

    # Tüm oturumları kapat
    revoke_all_tokens(g.user_id)

    logger.info(f"Password changed: user_id={g.user_id}")
    return jsonify({'success': True, 'message': 'Şifre başarıyla değiştirildi'}), 200
