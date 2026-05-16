"""
Akıllı Belediye – Kamyon Modeli
"""
from datetime import datetime
from app import db


class Truck(db.Model):
    """Çöp kamyonları tablosu."""
    __tablename__ = 'Trucks'

    truck_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    plate = db.Column(db.String(20), unique=True, nullable=False)
    model = db.Column(db.String(50), nullable=False)
    capacity = db.Column(db.Integer, nullable=False)
    status = db.Column(
        db.Enum('active', 'idle', 'maintenance', 'broken', name='truck_status'),
        nullable=False, default='idle'
    )
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # İlişkiler
    assignments = db.relationship('Assignment', backref='truck', lazy='dynamic')
    locations = db.relationship(
        'TruckLocation', backref='truck', lazy='dynamic', cascade='all, delete-orphan'
    )

    def to_dict(self):
        return {
            'truck_id': self.truck_id,
            'plate': self.plate,
            'model': self.model,
            'capacity': self.capacity,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

    def __repr__(self):
        return f'<Truck {self.plate} [{self.status}]>'
