"""
Akıllı Belediye – Rota Modeli
"""
import json
from datetime import datetime
from app import db


class Route(db.Model):
    """Toplama rotaları tablosu."""
    __tablename__ = 'Routes'

    route_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    route_name = db.Column(db.String(100), nullable=False)
    district = db.Column(db.String(100), nullable=False)
    estimated_distance = db.Column(db.Float, default=0)
    start_lat = db.Column(db.Float, nullable=False)
    start_lng = db.Column(db.Float, nullable=False)
    end_lat = db.Column(db.Float, nullable=False)
    end_lng = db.Column(db.Float, nullable=False)
    coordinates = db.Column(db.JSON, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # İlişkiler
    assignments = db.relationship('Assignment', backref='route', lazy='dynamic')

    def to_dict(self, include_coordinates=False):
        d = {
            'route_id': self.route_id,
            'route_name': self.route_name,
            'district': self.district,
            'estimated_distance': self.estimated_distance,
            'start_lat': self.start_lat,
            'start_lng': self.start_lng,
            'end_lat': self.end_lat,
            'end_lng': self.end_lng,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
        if include_coordinates:
            d['coordinates'] = self.coordinates
        return d

    def get_coordinates_list(self):
        """Koordinat verisini Python listesi olarak döndürür."""
        if self.coordinates is None:
            return []
        if isinstance(self.coordinates, str):
            return json.loads(self.coordinates)
        return self.coordinates

    def __repr__(self):
        return f'<Route {self.route_name} [{self.district}]>'
