"""
Akıllı Belediye – Çöp Toplama Verisi Modeli
"""
from datetime import datetime
from app import db


class Collection(db.Model):
    """Çöp toplama kayıtları tablosu."""
    __tablename__ = 'Collections'

    collection_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    assignment_id = db.Column(
        db.Integer,
        db.ForeignKey('Assignments.assignment_id', ondelete='CASCADE'),
        nullable=False
    )
    collected_weight = db.Column(db.Float, nullable=False)
    collection_time = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    recorded_by = db.Column(
        db.Integer,
        db.ForeignKey('Users.user_id', ondelete='SET NULL'),
        nullable=True
    )

    # İlişkiler
    recorder = db.relationship('User', foreign_keys=[recorded_by], backref='recorded_collections')

    def to_dict(self):
        return {
            'collection_id': self.collection_id,
            'assignment_id': self.assignment_id,
            'collected_weight': self.collected_weight,
            'collection_time': self.collection_time.isoformat() if self.collection_time else None,
            'recorded_by': self.recorded_by
        }

    def __repr__(self):
        return f'<Collection {self.collection_id} weight={self.collected_weight}kg>'
