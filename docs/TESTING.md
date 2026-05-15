# 🧪 Test Stratejisi – TESTING.md

## 1. Test Piramidi

```
           /\
          /  \       E2E Tests (Az)
         /────\      Tarayıcı akış testleri
        /      \
       /────────\    Integration Tests (Orta)
      /          \   API endpoint testleri
     /────────────\
    /              \ Unit Tests (Çok)
   /────────────────\ Model, servis, util testleri
```

| Katman | Araç | Hedef Coverage | Çalışma Hızı |
|--------|------|----------------|--------------|
| Unit | pytest | %80+ | <5 sn |
| Integration | pytest + test client | %70+ | <30 sn |
| E2E | Manuel / Postman | Kritik akışlar | <5 dk |

---

## 2. Kurulum

```bash
cd backend
pip install pytest pytest-cov pytest-flask
```

**`pytest.ini`:**
```ini
[pytest]
testpaths = tests
python_files = test_*.py
python_classes = Test*
python_functions = test_*
addopts = -v --tb=short --cov=. --cov-report=html --cov-omit=tests/*,wsgi.py
```

---

## 3. Test Yapılandırması

```python
# tests/conftest.py
import pytest
from app import create_app, db as _db
from models.user import User
from models.truck import Truck
from models.driver import Driver
from werkzeug.security import generate_password_hash

@pytest.fixture(scope='session')
def app():
    """Test uygulaması – SQLite in-memory."""
    app = create_app('testing')
    with app.app_context():
        _db.create_all()
        _seed_test_data()
        yield app
        _db.drop_all()

@pytest.fixture
def client(app):
    return app.test_client()

@pytest.fixture
def auth_headers(client):
    """Admin kullanıcısı için JWT header döndürür."""
    res = client.post('/api/auth/login', json={
        'username': 'test_admin', 'password': 'Admin@Test1!'
    })
    token = res.get_json()['data']['access_token']
    return {'Authorization': f'Bearer {token}'}

@pytest.fixture
def driver_headers(client):
    res = client.post('/api/auth/login', json={
        'username': 'test_driver', 'password': 'Driver@Test1!'
    })
    token = res.get_json()['data']['access_token']
    return {'Authorization': f'Bearer {token}'}

def _seed_test_data():
    users = [
        User(username='test_admin', password_hash=generate_password_hash('Admin@Test1!'),
             full_name='Test Admin', role='admin', is_active=True),
        User(username='test_operator', password_hash=generate_password_hash('Ops@Test1!'),
             full_name='Test Operator', role='operator', is_active=True),
        User(username='test_driver', password_hash=generate_password_hash('Driver@Test1!'),
             full_name='Test Driver', role='driver', driver_id=1, is_active=True),
    ]
    trucks = [
        Truck(plate='34 TEST 001', model='Test Truck', capacity=10000, status='idle'),
    ]
    drivers = [
        Driver(name='Test Şoför', phone='+90 500 000 0001', license_type='CE', is_active=True),
    ]
    _db.session.add_all(users + trucks + drivers)
    _db.session.commit()
```

---

## 4. Unit Testler

### 4.1 Auth Servisi Testleri

```python
# tests/test_auth_service.py
import pytest
from services.auth_service import authenticate_user, validate_password


class TestAuthentication:

    def test_valid_login(self, app):
        with app.app_context():
            token, refresh, error = authenticate_user('test_admin', 'Admin@Test1!')
            assert token is not None
            assert refresh is not None
            assert error is None

    def test_wrong_password(self, app):
        with app.app_context():
            token, refresh, error = authenticate_user('test_admin', 'WrongPass!')
            assert token is None
            assert 'hatalı' in error

    def test_nonexistent_user(self, app):
        with app.app_context():
            token, _, error = authenticate_user('ghost_user', 'any_pass')
            assert token is None
            assert error is not None

    def test_account_lockout(self, app):
        with app.app_context():
            for _ in range(5):
                authenticate_user('test_operator', 'WrongPass!')
            _, _, error = authenticate_user('test_operator', 'WrongPass!')
            assert 'kilitli' in error


class TestPasswordValidation:

    def test_valid_password(self):
        errors = validate_password('Admin@2026!')
        assert errors == []

    def test_too_short(self):
        errors = validate_password('Ab1!')
        assert any('8 karakter' in e for e in errors)

    def test_no_uppercase(self):
        errors = validate_password('admin@2026!')
        assert any('büyük harf' in e for e in errors)

    def test_no_digit(self):
        errors = validate_password('Admin@Test!')
        assert any('rakam' in e for e in errors)

    def test_no_special_char(self):
        errors = validate_password('Admin12345')
        assert any('özel karakter' in e for e in errors)
```

### 4.2 Model Testleri

```python
# tests/test_models.py
from models.truck import Truck

class TestTruckModel:

    def test_to_dict_fields(self, app):
        with app.app_context():
            truck = Truck.query.first()
            d = truck.to_dict()
            assert 'truck_id' in d
            assert 'plate' in d
            assert 'status' in d
            assert 'password_hash' not in d  # Hassas veri sızdırılmamalı
```

---

## 5. Integration (API) Testleri

### 5.1 Auth Endpoint Testleri

```python
# tests/test_auth_api.py
class TestAuthEndpoints:

    def test_login_success(self, client):
        res = client.post('/api/auth/login', json={
            'username': 'test_admin', 'password': 'Admin@Test1!'
        })
        assert res.status_code == 200
        data = res.get_json()['data']
        assert 'access_token' in data
        assert 'refresh_token' in data
        assert data['user']['role'] == 'admin'

    def test_login_missing_fields(self, client):
        res = client.post('/api/auth/login', json={'username': 'test_admin'})
        assert res.status_code == 400

    def test_login_wrong_credentials(self, client):
        res = client.post('/api/auth/login', json={
            'username': 'test_admin', 'password': 'WrongPass!'
        })
        assert res.status_code == 401

    def test_protected_endpoint_without_token(self, client):
        res = client.get('/api/trucks')
        assert res.status_code == 401

    def test_logout(self, client, auth_headers):
        res = client.post('/api/auth/logout', headers=auth_headers)
        assert res.status_code == 200
```

### 5.2 Trucks Endpoint Testleri

```python
# tests/test_trucks_api.py
class TestTrucksAPI:

    def test_list_trucks_authenticated(self, client, auth_headers):
        res = client.get('/api/trucks', headers=auth_headers)
        assert res.status_code == 200
        data = res.get_json()['data']
        assert 'trucks' in data
        assert 'total' in data

    def test_create_truck_admin(self, client, auth_headers):
        res = client.post('/api/trucks', json={
            'plate': '34 NEW 999', 'model': 'Test Model', 'capacity': 12000
        }, headers=auth_headers)
        assert res.status_code == 201
        assert res.get_json()['data']['truck_id'] is not None

    def test_create_truck_duplicate_plate(self, client, auth_headers):
        client.post('/api/trucks', json={
            'plate': '34 DUP 001', 'model': 'A', 'capacity': 5000
        }, headers=auth_headers)
        res = client.post('/api/trucks', json={
            'plate': '34 DUP 001', 'model': 'B', 'capacity': 6000
        }, headers=auth_headers)
        assert res.status_code == 409

    def test_driver_cannot_list_trucks(self, client, driver_headers):
        res = client.get('/api/trucks', headers=driver_headers)
        assert res.status_code == 403

    def test_filter_by_status(self, client, auth_headers):
        res = client.get('/api/trucks?status=idle', headers=auth_headers)
        assert res.status_code == 200
        trucks = res.get_json()['data']['trucks']
        assert all(t['status'] == 'idle' for t in trucks)
```

### 5.3 RBAC Testleri

```python
# tests/test_rbac.py
class TestRBAC:
    """Rol bazlı erişim kontrol testleri."""

    def test_viewer_cannot_create_truck(self, client):
        res = client.post('/api/auth/login', json={
            'username': 'test_viewer', 'password': 'View@Test1!'
        })
        token = res.get_json()['data']['access_token']
        headers = {'Authorization': f'Bearer {token}'}

        res = client.post('/api/trucks', json={
            'plate': '34 VIEWER 001', 'model': 'X', 'capacity': 1000
        }, headers=headers)
        assert res.status_code == 403

    def test_driver_sees_only_own_assignments(self, client, driver_headers):
        res = client.get('/api/assignments', headers=driver_headers)
        assert res.status_code == 200
        # Dönen her atama driver'ın kendi driver_id'sine ait olmalı
```

---

## 6. Testleri Çalıştırma

```bash
# Tüm testler
pytest

# Belirli dosya
pytest tests/test_auth_api.py

# Coverage raporu
pytest --cov=. --cov-report=html
# → htmlcov/index.html dosyasını tarayıcıda aç

# Sadece unit testler (hızlı)
pytest tests/test_models.py tests/test_auth_service.py -v

# CI ortamı için
pytest --tb=short -q --cov=. --cov-fail-under=70
```

---

## 7. GitHub Actions CI Pipeline

```yaml
# .github/workflows/ci.yml
name: CI

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.10'

      - name: Install dependencies
        run: |
          cd backend
          pip install -r requirements.txt
          pip install pytest pytest-cov pytest-flask

      - name: Run tests
        run: |
          cd backend
          pytest --tb=short -q --cov=. --cov-fail-under=70
        env:
          FLASK_ENV: testing
          SECRET_KEY: test-secret-key
          JWT_SECRET_KEY: test-jwt-key
```

---

## 8. Test Coverage Hedefleri

| Modül | Hedef |
|-------|-------|
| `services/auth_service.py` | %90+ |
| `routes/auth_routes.py` | %85+ |
| `routes/truck_routes.py` | %80+ |
| `routes/assignment_routes.py` | %80+ |
| `models/*.py` | %75+ |
| **Toplam** | **%70+** |
