"""
Akıllı Belediye – Model Katmanı
Tüm SQLAlchemy modellerini merkezi olarak export eder.
"""
from app import db

from .user import User, RefreshToken, LoginHistory
from .truck import Truck
from .driver import Driver
from .route import Route
from .assignment import Assignment
from .truck_location import TruckLocation
from .collection import Collection

__all__ = [
    'db',
    'User', 'RefreshToken', 'LoginHistory',
    'Truck', 'Driver', 'Route',
    'Assignment', 'TruckLocation', 'Collection'
]
