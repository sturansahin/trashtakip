"""
Akıllı Belediye – Şoför Modeli
"""
from datetime import datetime
from app import db


class Driver(db.Model):
    """Şoförler tablosu."""
    __tablename__ = 'Drivers'

    driver_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), unique=True, nullable=False)
    license_type = db.Column(db.String(10), nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    status = db.Column(
        db.Enum('available', 'busy', 'inactive', name='driver_status'),
        nullable=False, default='available'
    )
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # İlişkiler
    assignments = db.relationship('Assignment', backref='driver', lazy='dynamic')

    def to_dict(self):
        return {
            'driver_id': self.driver_id,
            'name': self.name,
            'phone': self.phone,
            'license_type': self.license_type,
            'is_active': self.is_active,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

    def __repr__(self):
        return f'<Driver {self.name} [{self.status}]>'
