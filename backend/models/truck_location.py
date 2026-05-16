"""
Akıllı Belediye – Kamyon GPS Konum Modeli
"""
from datetime import datetime
from app import db


class TruckLocation(db.Model):
    """Kamyon GPS konum logları tablosu."""
    __tablename__ = 'TruckLocations'

    location_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    truck_id = db.Column(
        db.Integer,
        db.ForeignKey('Trucks.truck_id', ondelete='CASCADE'),
        nullable=False
    )
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    speed = db.Column(db.Float, default=0)
    timestamp = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    def to_dict(self):
        return {
            'location_id': self.location_id,
            'truck_id': self.truck_id,
            'latitude': self.latitude,
            'longitude': self.longitude,
            'speed': self.speed,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None
        }

    def __repr__(self):
        return f'<TruckLocation truck={self.truck_id} ({self.latitude}, {self.longitude})>'
