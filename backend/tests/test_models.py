"""
Model Unit Tests
"""
from models.user import User
from models.truck import Truck
from models.driver import Driver
from models.route import Route


class TestUserModel:
    def test_to_dict(self, db, seed_data):
        user = User.query.filter_by(username='admin').first()
        d = user.to_dict()
        assert d['username'] == 'admin'
        assert d['role'] == 'admin'
        assert 'password_hash' not in d

    def test_to_dict_sensitive(self, db, seed_data):
        user = User.query.filter_by(username='admin').first()
        d = user.to_dict(include_sensitive=True)
        assert 'failed_login_attempts' in d

    def test_repr(self, db, seed_data):
        user = User.query.filter_by(username='admin').first()
        assert 'admin' in repr(user)


class TestTruckModel:
    def test_to_dict(self, db, seed_data):
        truck = Truck.query.first()
        d = truck.to_dict()
        assert 'plate' in d
        assert 'capacity' in d

    def test_repr(self, db, seed_data):
        truck = Truck.query.first()
        assert 'TST' in repr(truck)


class TestDriverModel:
    def test_to_dict_includes_operational_status(self, db, seed_data):
        driver = Driver.query.first()
        d = driver.to_dict()
        assert d['status'] == 'available'
        assert 'updated_at' in d


class TestRouteModel:
    def test_get_coordinates_list(self, db, seed_data):
        route = Route.query.first()
        coords = route.get_coordinates_list()
        assert isinstance(coords, list)
        assert len(coords) >= 2

    def test_to_dict_with_coordinates(self, db, seed_data):
        route = Route.query.first()
        d = route.to_dict(include_coordinates=True)
        assert 'coordinates' in d
