"""
Akıllı Belediye – Kimlik Doğrulama Servisi
JWT üretimi, doğrulama, hesap kilitleme, şifre politikası
"""
import re
import jwt
import hashlib
import secrets
import logging
from datetime import datetime, timedelta
from flask import current_app
from werkzeug.security import check_password_hash, generate_password_hash
from models.user import User, RefreshToken, LoginHistory
from app import db

logger = logging.getLogger(__name__)


def authenticate_user(username, password, ip_address=None, user_agent=None):
    """
    Kullanıcıyı doğrular, token üretir.
    Returns: (access_token, refresh_token, error_message)
    """
    user = User.query.filter_by(username=username, is_active=True).first()

    if not user:
        # Timing attack koruması: kullanıcı yoksa bile hash kontrolü yap
        check_password_hash(
            'pbkdf2:sha256:260000$dummy$dummyhash', password
        )
        _log_attempt(None, username, False, ip_address, user_agent, 'USER_NOT_FOUND')
        return None, None, 'Kullanıcı adı veya şifre hatalı'

    # Kilit kontrolü
    if user.locked_until and user.locked_until > datetime.utcnow():
        mins = int((user.locked_until - datetime.utcnow()).total_seconds() / 60) + 1
        _log_attempt(user.user_id, username, False, ip_address, user_agent, 'ACCOUNT_LOCKED')
        return None, None, f'Hesabınız {mins} dakika kilitli'

    if not check_password_hash(user.password_hash, password):
        user.failed_login_attempts += 1
        max_attempts = current_app.config.get('MAX_FAILED_LOGIN_ATTEMPTS', 5)
        if user.failed_login_attempts >= max_attempts:
            lock_mins = current_app.config.get('ACCOUNT_LOCK_DURATION_MINUTES', 15)
            user.locked_until = datetime.utcnow() + timedelta(minutes=lock_mins)
            user.failed_login_attempts = 0
            logger.warning(f"Account locked: user={username}, lock_duration={lock_mins}min")
        db.session.commit()
        _log_attempt(user.user_id, username, False, ip_address, user_agent, 'WRONG_PASSWORD')
        return None, None, 'Kullanıcı adı veya şifre hatalı'

    # Başarılı giriş
    user.failed_login_attempts = 0
    user.locked_until = None
    user.last_login_at = datetime.utcnow()
    user.last_login_ip = ip_address
    db.session.commit()

    access_token = _generate_access_token(user)
    refresh_token = _generate_refresh_token(user, ip_address, user_agent)
    _log_attempt(user.user_id, username, True, ip_address, user_agent, None)

    logger.info(f"Login success: user={username}, role={user.role}")
    return access_token, refresh_token, None


def refresh_access_token(raw_refresh_token):
    """
    Refresh token ile yeni access token üretir (token rotation).
    Returns: (new_access_token, new_refresh_token, error_message)
    """
    token_hash = hashlib.sha256(raw_refresh_token.encode()).hexdigest()
    token_record = RefreshToken.query.filter_by(
        token_hash=token_hash,
        revoked=False
    ).first()

    if not token_record:
        return None, None, 'Geçersiz refresh token'

    if token_record.expires_at < datetime.utcnow():
        token_record.revoked = True
        db.session.commit()
        return None, None, 'Refresh token süresi dolmuş'

    # Eski token'i iptal et (rotation)
    token_record.revoked = True
    db.session.commit()

    user = User.query.get(token_record.user_id)
    if not user or not user.is_active:
        return None, None, 'Kullanıcı hesabı aktif değil'

    new_access_token = _generate_access_token(user)
    new_refresh_token = _generate_refresh_token(
        user, token_record.ip_address, token_record.user_agent
    )

    return new_access_token, new_refresh_token, None


def revoke_all_tokens(user_id):
    """Kullanıcının tüm aktif refresh token'larını iptal eder."""
    RefreshToken.query.filter_by(
        user_id=user_id,
        revoked=False
    ).update({'revoked': True})
    db.session.commit()


def validate_password(password, username=''):
    """
    Şifre politikası kontrolü.
    Returns: list of error messages (boş = geçerli)
    """
    errors = []
    if len(password) < 8:
        errors.append('En az 8 karakter olmalıdır')
    if not re.search(r'[A-Z]', password):
        errors.append('En az 1 büyük harf içermelidir')
    if not re.search(r'\d', password):
        errors.append('En az 1 rakam içermelidir')
    if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
        errors.append('En az 1 özel karakter içermelidir')
    if username and username.lower() in password.lower():
        errors.append('Kullanıcı adını içeremez')
    return errors


def _generate_access_token(user):
    """JWT Access Token üretir."""
    payload = {
        'sub': user.user_id,
        'username': user.username,
        'role': user.role,
        'driver_id': user.driver_id,
        'iat': datetime.utcnow(),
        'exp': datetime.utcnow() + timedelta(
            seconds=current_app.config.get('JWT_ACCESS_TOKEN_EXPIRES', 3600)
        )
    }
    return jwt.encode(payload, current_app.config['JWT_SECRET_KEY'], algorithm='HS256')


def _generate_refresh_token(user, ip_address=None, user_agent=None):
    """Refresh Token üretir ve veritabanına kaydeder."""
    raw_token = secrets.token_urlsafe(64)
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()

    record = RefreshToken(
        user_id=user.user_id,
        token_hash=token_hash,
        expires_at=datetime.utcnow() + timedelta(
            seconds=current_app.config.get('JWT_REFRESH_TOKEN_EXPIRES', 7 * 24 * 3600)
        ),
        ip_address=ip_address,
        user_agent=user_agent
    )
    db.session.add(record)
    db.session.commit()
    return raw_token


def _log_attempt(user_id, username, success, ip, agent, reason):
    """Giriş denemesini LoginHistory'ye kaydeder."""
    try:
        log = LoginHistory(
            user_id=user_id,
            username_attempt=username,
            success=success,
            ip_address=ip,
            user_agent=agent,
            failure_reason=reason
        )
        db.session.add(log)
        db.session.commit()
    except Exception as e:
        logger.error(f"Login log error: {e}")
        db.session.rollback()
