# 🛠️ İmplementasyon Kılavuzu – IMPLEMENTATION.md

## 1. Genel Bakış

Bu döküman, backend'i sıfırdan kodlayacak bir developer için adım adım implementasyon rehberidir. **Application Factory Pattern** kullanılır.

---

## 2. Klasör Yapısı

```
backend/
├── app.py                    # Uygulama fabrikası (create_app)
├── config.py                 # Ortam yapılandırmaları
├── wsgi.py                   # Gunicorn entry point
├── requirements.txt          # Python bağımlılıkları
│
├── models/
│   ├── __init__.py           # db nesnesini export et
│   ├── user.py               # User, RefreshToken, LoginHistory
│   ├── truck.py              # Truck
│   ├── driver.py             # Driver
│   ├── route.py              # Route
│   ├── assignment.py         # Assignment
│   ├── truck_location.py     # TruckLocation
│   └── collection.py         # Collection
│
├── routes/
│   ├── __init__.py
│   ├── auth_routes.py        # /api/auth/*
│   ├── user_routes.py        # /api/users/*  (admin only)
│   ├── truck_routes.py       # /api/trucks/*
│   ├── driver_routes.py      # /api/drivers/*
│   ├── route_routes.py       # /api/routes/*
│   ├── assignment_routes.py  # /api/assignments/*
│   ├── gps_routes.py         # /api/trucks/location
│   ├── collection_routes.py  # /api/collections/*
│   ├── report_routes.py      # /api/reports/*
│   └── health_routes.py      # /api/health
│
└── services/
    ├── __init__.py
    ├── auth_service.py       # JWT üretimi, doğrulama, kilitleme
    ├── route_service.py      # OpenRouteService entegrasyonu
    ├── gps_service.py        # GPS simülasyon motoru
    └── analytics_service.py  # Dashboard ve rapor metrikleri
```

---

## 3. Model Implementasyonları

### 3.1 User Modeli

```python
# models/user.py
from datetime import datetime
from app import db

class User(db.Model):
    __tablename__ = 'Users'

    user_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True)
    role = db.Column(db.Enum('admin', 'operator', 'driver', 'viewer'), nullable=False, default='viewer')
    driver_id = db.Column(db.Integer, db.ForeignKey('Drivers.driver_id'), nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    failed_login_attempts = db.Column(db.SmallInteger, default=0)
    locked_until = db.Column(db.DateTime, nullable=True)
    last_login_at = db.Column(db.DateTime, nullable=True)
    last_login_ip = db.Column(db.String(45), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # İlişkiler
    refresh_tokens = db.relationship('RefreshToken', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    login_history = db.relationship('LoginHistory', backref='user', lazy='dynamic')

    def to_dict(self, include_sensitive=False):
        d = {
            'user_id': self.user_id,
            'username': self.username,
            'full_name': self.full_name,
            'email': self.email,
            'role': self.role,
            'driver_id': self.driver_id,
            'is_active': self.is_active,
            'last_login_at': self.last_login_at.isoformat() if self.last_login_at else None,
            'created_at': self.created_at.isoformat()
        }
        return d
```

### 3.2 Truck Modeli

```python
# models/truck.py
from datetime import datetime
from app import db

class Truck(db.Model):
    __tablename__ = 'Trucks'

    truck_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    plate = db.Column(db.String(20), unique=True, nullable=False)
    model = db.Column(db.String(50), nullable=False)
    capacity = db.Column(db.Integer, nullable=False)
    status = db.Column(db.Enum('active', 'idle', 'maintenance', 'broken'), default='idle')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # İlişkiler
    assignments = db.relationship('Assignment', backref='truck', lazy='dynamic')
    locations = db.relationship('TruckLocation', backref='truck', lazy='dynamic',
                                 cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'truck_id': self.truck_id,
            'plate': self.plate,
            'model': self.model,
            'capacity': self.capacity,
            'status': self.status,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }
```

### 3.3 Assignment Modeli

```python
# models/assignment.py
from datetime import datetime
from app import db

class Assignment(db.Model):
    __tablename__ = 'Assignments'

    assignment_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    truck_id = db.Column(db.Integer, db.ForeignKey('Trucks.truck_id'), nullable=False)
    driver_id = db.Column(db.Integer, db.ForeignKey('Drivers.driver_id'), nullable=False)
    route_id = db.Column(db.Integer, db.ForeignKey('Routes.route_id'), nullable=False)
    assignment_date = db.Column(db.Date, nullable=False)
    status = db.Column(
        db.Enum('pending', 'in_progress', 'completed', 'cancelled'),
        default='pending'
    )
    created_by = db.Column(db.Integer, db.ForeignKey('Users.user_id'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # İlişkiler
    collections = db.relationship('Collection', backref='assignment', lazy='dynamic',
                                   cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'assignment_id': self.assignment_id,
            'truck': self.truck.to_dict() if self.truck else None,
            'driver': self.driver.to_dict() if self.driver else None,
            'route': self.route.to_dict() if self.route else None,
            'assignment_date': self.assignment_date.isoformat(),
            'status': self.status,
            'created_at': self.created_at.isoformat()
        }
```

---

## 4. Auth Servisi

```python
# services/auth_service.py
import jwt
import hashlib
import secrets
from datetime import datetime, timedelta
from flask import current_app
from werkzeug.security import check_password_hash, generate_password_hash
from models.user import User, RefreshToken, LoginHistory
from app import db

def authenticate_user(username, password, ip_address=None, user_agent=None):
    """Kullanıcıyı doğrular, token üretir."""
    user = User.query.filter_by(username=username, is_active=True).first()

    if not user:
        check_password_hash('dummy_hash', password)  # timing attack koruması
        _log_attempt(None, username, False, ip_address, user_agent, 'USER_NOT_FOUND')
        return None, None, 'Kullanıcı adı veya şifre hatalı'

    # Kilit kontrolü
    if user.locked_until and user.locked_until > datetime.utcnow():
        mins = int((user.locked_until - datetime.utcnow()).total_seconds() / 60) + 1
        return None, None, f'Hesabınız {mins} dakika kilitli'

    if not check_password_hash(user.password_hash, password):
        user.failed_login_attempts += 1
        max_attempts = current_app.config['MAX_FAILED_LOGIN_ATTEMPTS']
        if user.failed_login_attempts >= max_attempts:
            lock_mins = current_app.config['ACCOUNT_LOCK_DURATION_MINUTES']
            user.locked_until = datetime.utcnow() + timedelta(minutes=lock_mins)
            user.failed_login_attempts = 0
        db.session.commit()
        _log_attempt(user.user_id, username, False, ip_address, user_agent, 'WRONG_PASSWORD')
        return None, None, 'Kullanıcı adı veya şifre hatalı'

    # Başarılı giriş
    user.failed_login_attempts = 0
    user.locked_until = None
    user.last_login_at = datetime.utcnow()
    user.last_login_ip = ip_address
    db.session.commit()

    access_token = _generate_access_token(user)
    refresh_token = _generate_refresh_token(user, ip_address, user_agent)
    _log_attempt(user.user_id, username, True, ip_address, user_agent, None)

    return access_token, refresh_token, None


def _generate_access_token(user):
    payload = {
        'sub': user.user_id,
        'username': user.username,
        'role': user.role,
        'driver_id': user.driver_id,
        'iat': datetime.utcnow(),
        'exp': datetime.utcnow() + timedelta(
            seconds=current_app.config['JWT_ACCESS_TOKEN_EXPIRES']
        )
    }
    return jwt.encode(payload, current_app.config['JWT_SECRET_KEY'], algorithm='HS256')


def _generate_refresh_token(user, ip_address=None, user_agent=None):
    raw_token = secrets.token_urlsafe(64)
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    record = RefreshToken(
        user_id=user.user_id,
        token_hash=token_hash,
        expires_at=datetime.utcnow() + timedelta(
            seconds=current_app.config['JWT_REFRESH_TOKEN_EXPIRES']
        ),
        ip_address=ip_address,
        user_agent=user_agent
    )
    db.session.add(record)
    db.session.commit()
    return raw_token


def _log_attempt(user_id, username, success, ip, agent, reason):
    log = LoginHistory(
        user_id=user_id,
        username_attempt=username,
        success=success,
        ip_address=ip,
        user_agent=agent,
        failure_reason=reason
    )
    db.session.add(log)
    db.session.commit()
```

---

## 5. JWT Decorator'lar

```python
# routes/auth_routes.py (decorator kısmı)
import jwt
from functools import wraps
from flask import request, jsonify, current_app, g

def jwt_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        if not token:
            return jsonify({'success': False, 'error': {'code': 'UNAUTHORIZED', 'message': 'Token gerekli'}}), 401
        try:
            payload = jwt.decode(token, current_app.config['JWT_SECRET_KEY'], algorithms=['HS256'])
            g.user_id = payload['sub']
            g.user_role = payload['role']
            g.driver_id = payload.get('driver_id')
        except jwt.ExpiredSignatureError:
            return jsonify({'success': False, 'error': {'code': 'TOKEN_EXPIRED', 'message': 'Token süresi dolmuş'}}), 401
        except jwt.InvalidTokenError:
            return jsonify({'success': False, 'error': {'code': 'INVALID_TOKEN', 'message': 'Geçersiz token'}}), 401
        return f(*args, **kwargs)
    return decorated


def role_required(*roles):
    def decorator(f):
        @wraps(f)
        @jwt_required
        def decorated(*args, **kwargs):
            if g.user_role not in roles:
                return jsonify({'success': False, 'error': {'code': 'FORBIDDEN', 'message': 'Yetersiz yetki'}}), 403
            return f(*args, **kwargs)
        return decorated
    return decorator
```

---

## 6. Örnek Route İmplementasyonu

```python
# routes/truck_routes.py
from flask import Blueprint, request, jsonify
from models.truck import Truck
from app import db
from .auth_routes import jwt_required, role_required

truck_bp = Blueprint('trucks', __name__)


@truck_bp.route('', methods=['GET'])
@jwt_required
def get_trucks():
    status = request.args.get('status')
    page = int(request.args.get('page', 1))
    per_page = min(int(request.args.get('per_page', 20)), 100)

    query = Truck.query
    if status:
        query = query.filter_by(status=status)

    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        'success': True,
        'data': {
            'trucks': [t.to_dict() for t in pagination.items],
            'total': pagination.total,
            'page': page,
            'per_page': per_page,
            'pages': pagination.pages,
            'has_next': pagination.has_next
        }
    })


@truck_bp.route('', methods=['POST'])
@role_required('admin', 'operator')
def create_truck():
    data = request.get_json()

    # Validasyon
    errors = []
    if not data.get('plate'):
        errors.append('Plaka zorunludur')
    elif Truck.query.filter_by(plate=data['plate']).first():
        return jsonify({'success': False, 'error': {'code': 'CONFLICT', 'message': 'Bu plaka zaten kayıtlı'}}), 409
    if not data.get('model'):
        errors.append('Model zorunludur')
    if not data.get('capacity') or int(data.get('capacity', 0)) <= 0:
        errors.append('Kapasite pozitif bir sayı olmalıdır')
    if errors:
        return jsonify({'success': False, 'error': {'code': 'VALIDATION_ERROR', 'message': ', '.join(errors)}}), 400

    truck = Truck(
        plate=data['plate'],
        model=data['model'],
        capacity=int(data['capacity']),
        status=data.get('status', 'idle')
    )
    db.session.add(truck)
    db.session.commit()

    return jsonify({'success': True, 'data': {'truck_id': truck.truck_id}, 'message': 'Kamyon eklendi'}), 201


@truck_bp.route('/<int:truck_id>', methods=['DELETE'])
@role_required('admin')
def delete_truck(truck_id):
    truck = Truck.query.get_or_404(truck_id)
    if truck.assignments.filter_by(status='in_progress').first():
        return jsonify({'success': False, 'error': {'code': 'CONFLICT', 'message': 'Aktif ataması olan kamyon silinemez'}}), 409
    db.session.delete(truck)
    db.session.commit()
    return jsonify({'success': True, 'message': 'Kamyon silindi'})
```

---

## 7. OpenRouteService Entegrasyonu

```python
# services/route_service.py
import requests
from flask import current_app
from math import radians, sin, cos, sqrt, atan2

def generate_route(start_coords, end_coords):
    """
    OpenRouteService API'sinden rota koordinatları alır.
    start_coords, end_coords: [longitude, latitude] formatında (ORS standardı)
    """
    api_key = current_app.config['ORS_API_KEY']
    url = f"{current_app.config['ORS_BASE_URL']}/directions/driving-car"

    headers = {
        'Authorization': api_key,
        'Content-Type': 'application/json'
    }
    body = {
        'coordinates': [
            [start_coords[1], start_coords[0]],  # ORS: [lng, lat]
            [end_coords[1], end_coords[0]]
        ]
    }

    try:
        response = requests.post(url, json=body, headers=headers, timeout=10)
        response.raise_for_status()
        data = response.json()

        # ORS koordinatlarını [lat, lng] formatına çevir
        raw_coords = data['routes'][0]['geometry']['coordinates']
        coordinates = [[c[1], c[0]] for c in raw_coords]  # [lat, lng]
        distance_km = data['routes'][0]['summary']['distance'] / 1000

        return coordinates, round(distance_km, 2)

    except requests.exceptions.Timeout:
        raise Exception('OpenRouteService zaman aşımı')
    except requests.exceptions.RequestException as e:
        raise Exception(f'OpenRouteService hatası: {str(e)}')


def haversine_distance(lat1, lng1, lat2, lng2):
    """İki koordinat arasındaki mesafeyi km cinsinden hesaplar."""
    R = 6371
    lat1, lng1, lat2, lng2 = map(radians, [lat1, lng1, lat2, lng2])
    dlat = lat2 - lat1
    dlng = lng2 - lng1
    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlng/2)**2
    return R * 2 * atan2(sqrt(a), sqrt(1-a))
```

---

## 8. Uygulama Başlatma Sırası

```bash
# 1. Sanal ortam kur
cd backend
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# 2. Bağımlılıkları yükle
pip install -r requirements.txt

# 3. Ortam değişkenlerini ayarla
cp ../.env.example .env
# .env dosyasını düzenle

# 4. Veritabanını oluştur
mysql -u root -p < ../database/schema.sql
mysql -u root -p akilli_belediye < ../database/seed.sql

# 5. Development sunucusunu başlat
flask --app app run --debug --port 5000

# 6. Production (Gunicorn)
gunicorn --bind 0.0.0.0:5000 --workers 4 --timeout 120 wsgi:app
```

---

## 9. Pagination Standartı

Tüm liste endpoint'leri aynı pagination formatını kullanır:

```json
{
  "success": true,
  "data": {
    "items": [...],
    "total": 145,
    "page": 2,
    "per_page": 20,
    "pages": 8,
    "has_next": true,
    "has_prev": true
  }
}
```
