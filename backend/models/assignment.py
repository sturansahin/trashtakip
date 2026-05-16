"""
Akıllı Belediye – Atama Modeli (Core Table)
"""
from datetime import datetime
from app import db


class Assignment(db.Model):
    """Şoför-Kamyon-Rota atama tablosu."""
    __tablename__ = 'Assignments'

    assignment_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    truck_id = db.Column(db.Integer, db.ForeignKey('Trucks.truck_id'), nullable=False)
    driver_id = db.Column(db.Integer, db.ForeignKey('Drivers.driver_id'), nullable=False)
    route_id = db.Column(db.Integer, db.ForeignKey('Routes.route_id'), nullable=False)
    assignment_date = db.Column(db.Date, nullable=False)
    status = db.Column(
        db.Enum('pending', 'in_progress', 'completed', 'cancelled', name='assignment_status'),
        nullable=False, default='pending'
    )
    created_by = db.Column(
        db.Integer,
        db.ForeignKey('Users.user_id', ondelete='SET NULL'),
        nullable=True
    )
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # İlişkiler
    collections = db.relationship(
        'Collection', backref='assignment', lazy='dynamic', cascade='all, delete-orphan'
    )
    creator = db.relationship('User', foreign_keys=[created_by], backref='created_assignments')

    def to_dict(self, include_relations=True):
        d = {
            'assignment_id': self.assignment_id,
            'truck_id': self.truck_id,
            'driver_id': self.driver_id,
            'route_id': self.route_id,
            'assignment_date': self.assignment_date.isoformat() if self.assignment_date else None,
            'status': self.status,
            'created_by': self.created_by,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
        if include_relations:
            d['truck'] = self.truck.to_dict() if self.truck else None
            d['driver'] = self.driver.to_dict() if self.driver else None
            d['route'] = self.route.to_dict() if self.route else None
        return d

    def __repr__(self):
        return f'<Assignment {self.assignment_id} [{self.status}]>'
