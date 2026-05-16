"""
Akıllı Belediye – Test Configuration & Fixtures
"""
import pytest
from werkzeug.security import generate_password_hash
from app import create_app, db as _db
from models.user import User
from models.truck import Truck
from models.driver import Driver
from models.route import Route
from models.assignment import Assignment


@pytest.fixture(scope='session')
def app():
    """Test uygulaması oluştur."""
    app = create_app('testing')
    with app.app_context():
        _db.create_all()
        yield app
        _db.drop_all()


@pytest.fixture(scope='function')
def db(app):
    """Her test için temiz DB."""
    with app.app_context():
        _db.create_all()
        yield _db
        _db.session.rollback()
        for table in reversed(_db.metadata.sorted_tables):
            _db.session.execute(table.delete())
        _db.session.commit()


@pytest.fixture
def client(app):
    """Test client."""
    return app.test_client()


@pytest.fixture
def seed_data(db):
    """Temel test verisi oluştur."""
    # Admin user
    admin = User(
        username='admin',
        password_hash=generate_password_hash('Admin@2026!', method='pbkdf2:sha256'),
        full_name='Test Admin',
        email='admin@test.com',
        role='admin',
        is_active=True
    )
    db.session.add(admin)

    # Operator
    operator = User(
        username='operator1',
        password_hash=generate_password_hash('Ops@2026!', method='pbkdf2:sha256'),
        full_name='Test Operator',
        email='ops@test.com',
        role='operator',
        is_active=True
    )
    db.session.add(operator)

    # Driver
    driver_record = Driver(name='Test Şoför', phone='+90 555 111 0001', license_type='CE', is_active=True)
    db.session.add(driver_record)
    db.session.flush()

    driver_user = User(
        username='driver1',
        password_hash=generate_password_hash('Driver@2026!', method='pbkdf2:sha256'),
        full_name='Test Driver',
        email='driver@test.com',
        role='driver',
        driver_id=driver_record.driver_id,
        is_active=True
    )
    db.session.add(driver_user)

    # Viewer
    viewer = User(
        username='viewer1',
        password_hash=generate_password_hash('View@2026!', method='pbkdf2:sha256'),
        full_name='Test Viewer',
        email='viewer@test.com',
        role='viewer',
        is_active=True
    )
    db.session.add(viewer)

    # Truck
    truck = Truck(plate='34 TST 001', model='Test Truck', capacity=12000, status='idle')
    db.session.add(truck)

    # Route
    route = Route(
        route_name='Test Rota', district='Kadıköy',
        estimated_distance=5.0,
        start_lat=40.99, start_lng=29.03,
        end_lat=40.98, end_lng=29.02,
        coordinates=[[40.99, 29.03], [40.98, 29.02]]
    )
    db.session.add(route)

    db.session.commit()
    return {
        'admin': admin, 'operator': operator,
        'driver_user': driver_user, 'driver': driver_record,
        'viewer': viewer, 'truck': truck, 'route': route
    }


def login_user(client, username, password):
    """Yardımcı: Login yapıp token döner."""
    res = client.post('/api/auth/login', json={
        'username': username,
        'password': password
    })
    data = res.get_json()
    if data.get('success'):
        return data['data']['access_token']
    return None


def auth_header(token):
    """Authorization header oluştur."""
    return {'Authorization': f'Bearer {token}', 'Content-Type': 'application/json'}
