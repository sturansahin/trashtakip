"""
Akıllı Belediye – Kullanıcı Modelleri
User, RefreshToken, LoginHistory
"""
from datetime import datetime
from app import db


class User(db.Model):
    """Sistem kullanıcıları tablosu."""
    __tablename__ = 'Users'

    user_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True)
    role = db.Column(
        db.Enum('admin', 'operator', 'driver', 'viewer', name='user_role'),
        nullable=False, default='viewer'
    )
    driver_id = db.Column(db.Integer, db.ForeignKey('Drivers.driver_id'), nullable=True)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    failed_login_attempts = db.Column(db.SmallInteger, default=0, nullable=False)
    locked_until = db.Column(db.DateTime, nullable=True)
    last_login_at = db.Column(db.DateTime, nullable=True)
    last_login_ip = db.Column(db.String(45), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # İlişkiler
    refresh_tokens = db.relationship(
        'RefreshToken', backref='user', lazy='dynamic', cascade='all, delete-orphan'
    )
    login_history = db.relationship(
        'LoginHistory', backref='user', lazy='dynamic'
    )

    def to_dict(self, include_sensitive=False):
        """Kullanıcı bilgilerini dictionary olarak döndürür."""
        d = {
            'user_id': self.user_id,
            'username': self.username,
            'full_name': self.full_name,
            'email': self.email,
            'role': self.role,
            'driver_id': self.driver_id,
            'is_active': self.is_active,
            'last_login_at': self.last_login_at.isoformat() if self.last_login_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
        if include_sensitive:
            d['failed_login_attempts'] = self.failed_login_attempts
            d['locked_until'] = self.locked_until.isoformat() if self.locked_until else None
            d['last_login_ip'] = self.last_login_ip
        return d

    def __repr__(self):
        return f'<User {self.username} [{self.role}]>'


class RefreshToken(db.Model):
    """JWT Refresh Token kayıtları."""
    __tablename__ = 'RefreshTokens'

    token_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('Users.user_id', ondelete='CASCADE'), nullable=False)
    token_hash = db.Column(db.String(255), unique=True, nullable=False)
    expires_at = db.Column(db.DateTime, nullable=False)
    revoked = db.Column(db.Boolean, default=False, nullable=False)
    user_agent = db.Column(db.String(255), nullable=True)
    ip_address = db.Column(db.String(45), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<RefreshToken {self.token_id} user={self.user_id} revoked={self.revoked}>'


class LoginHistory(db.Model):
    """Kullanıcı giriş geçmişi (audit log)."""
    __tablename__ = 'LoginHistory'

    log_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey('Users.user_id', ondelete='SET NULL'),
        nullable=True
    )
    username_attempt = db.Column(db.String(50), nullable=False)
    success = db.Column(db.Boolean, nullable=False)
    ip_address = db.Column(db.String(45), nullable=True)
    user_agent = db.Column(db.String(255), nullable=True)
    failure_reason = db.Column(db.String(100), nullable=True)
    logged_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'log_id': self.log_id,
            'user_id': self.user_id,
            'username_attempt': self.username_attempt,
            'success': self.success,
            'ip_address': self.ip_address,
            'user_agent': self.user_agent,
            'failure_reason': self.failure_reason,
            'logged_at': self.logged_at.isoformat() if self.logged_at else None
        }

    def __repr__(self):
        return f'<LoginHistory {self.username_attempt} success={self.success}>'
