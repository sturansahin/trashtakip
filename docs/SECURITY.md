# 🔐 Güvenlik – SECURITY.md

## 1. Genel Bakış

Sistemin güvenlik mimarisi **Defense in Depth** (Derinlemesine Savunma) prensibiyle tasarlanmıştır. Her katmanda ayrı güvenlik önlemleri uygulanır.

```
┌─────────────────────────────────────┐
│  Layer 1: Network (HTTPS, CORS)    │
├─────────────────────────────────────┤
│  Layer 2: Authentication (JWT)     │
├─────────────────────────────────────┤
│  Layer 3: Authorization (RBAC)     │
├─────────────────────────────────────┤
│  Layer 4: Input Validation         │
├─────────────────────────────────────┤
│  Layer 5: Database Security        │
├─────────────────────────────────────┤
│  Layer 6: Logging & Monitoring     │
└─────────────────────────────────────┘
```

---

## 2. JWT Authentication

### 2.1 Akış

```
1. POST /api/auth/login { username, password }
         │
         ▼
2. Kullanıcı doğrulama (DB lookup + bcrypt verify)
         │
         ▼
3. JWT token üretimi (access + refresh)
         │
         ▼
4. Response: { access_token, refresh_token, expires_in }
         │
         ▼
5. Client: Authorization: Bearer <access_token>
         │
         ▼
6. Backend: @jwt_required decorator → token doğrulama
```

### 2.2 Token Yapısı

```json
{
  "header": {
    "alg": "HS256",
    "typ": "JWT"
  },
  "payload": {
    "sub": 1,
    "role": "admin",
    "iat": 1715788800,
    "exp": 1715792400
  }
}
```

### 2.3 Token Süreleri

| Token Tipi | Süre | Kullanım |
|------------|------|----------|
| Access Token | 1 saat | API istekleri |
| Refresh Token | 7 gün | Access token yenileme |

### 2.4 Implementasyon

```python
import jwt
from functools import wraps
from flask import request, jsonify, current_app

def generate_tokens(user_id, role):
    """Access ve refresh token üretir."""
    access_payload = {
        'sub': user_id,
        'role': role,
        'iat': datetime.utcnow(),
        'exp': datetime.utcnow() + timedelta(hours=1)
    }
    refresh_payload = {
        'sub': user_id,
        'type': 'refresh',
        'exp': datetime.utcnow() + timedelta(days=7)
    }

    access_token = jwt.encode(access_payload, current_app.config['JWT_SECRET_KEY'], algorithm='HS256')
    refresh_token = jwt.encode(refresh_payload, current_app.config['JWT_SECRET_KEY'], algorithm='HS256')

    return {
        'access_token': access_token,
        'refresh_token': refresh_token,
        'expires_in': 3600
    }

def jwt_required(f):
    """JWT doğrulama decorator'ı."""
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        if not token:
            return jsonify({'error': 'Token gerekli'}), 401
        try:
            payload = jwt.decode(token, current_app.config['JWT_SECRET_KEY'], algorithms=['HS256'])
            request.user_id = payload['sub']
            request.user_role = payload['role']
        except jwt.ExpiredSignatureError:
            return jsonify({'error': 'Token süresi dolmuş'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'error': 'Geçersiz token'}), 401
        return f(*args, **kwargs)
    return decorated
```

---

## 3. Hesap Kilitleme & Brute-Force Koruması

### 3.1 Kilitleme Mantığı

```python
MAX_FAILED_ATTEMPTS = 5
LOCK_DURATION_MINUTES = 15

def authenticate_user(username, password):
    user = User.query.filter_by(username=username).first()

    if not user:
        # Timing attack'a karşı: kullanıcı yoksa da geçikme ekle
        check_password_hash('dummy', password)
        log_failed_attempt(None, username, 'USER_NOT_FOUND')
        return None, 'Kullanıcı adı veya şifre hatalı'

    # Kilit kontrolü
    if user.locked_until and user.locked_until > datetime.utcnow():
        remaining = int((user.locked_until - datetime.utcnow()).total_seconds() / 60)
        return None, f'Hesabınız {remaining} dakika kilitli.'

    if not check_password_hash(user.password_hash, password):
        user.failed_login_attempts += 1
        if user.failed_login_attempts >= MAX_FAILED_ATTEMPTS:
            user.locked_until = datetime.utcnow() + timedelta(minutes=LOCK_DURATION_MINUTES)
            user.failed_login_attempts = 0
        db.session.commit()
        log_failed_attempt(user.user_id, username, 'WRONG_PASSWORD')
        return None, 'Kullanıcı adı veya şifre hatalı'

    # Başarılı giriş: sayacı sıfırla
    user.failed_login_attempts = 0
    user.locked_until = None
    user.last_login_at = datetime.utcnow()
    user.last_login_ip = request.remote_addr
    db.session.commit()
    return user, None
```

---

## 4. Refresh Token Rotation & Blacklist

### 4.1 Token Rotation
Her `/api/auth/refresh` çağrısında:
1. Eski refresh token **iptal edilir** (`revoked = TRUE`)
2. Yeni refresh token üretilir ve veritabanına kaydedilir

```python
def refresh_access_token(old_refresh_token):
    # Eski token'i doğrula
    token_record = RefreshToken.query.filter_by(
        token_hash=hash_token(old_refresh_token),
        revoked=False
    ).first()

    if not token_record or token_record.expires_at < datetime.utcnow():
        return None, 'Geçersiz veya süresi dolmuş token'

    # Eski token'i iptal et (rotation)
    token_record.revoked = True
    db.session.commit()

    # Yeni token üret
    user = User.query.get(token_record.user_id)
    new_tokens = generate_tokens(user.user_id, user.role)
    save_refresh_token(user.user_id, new_tokens['refresh_token'])
    return new_tokens, None
```

### 4.2 Logout – Token Blacklist

```python
def logout(user_id, refresh_token):
    # Tüm aktif refresh token'ları iptal et
    RefreshToken.query.filter_by(
        user_id=user_id,
        revoked=False
    ).update({'revoked': True})
    db.session.commit()
```

### 4.3 Expired Token Temizleme (Cron)

```sql
-- 7 günden eski iptal edilmiş token'ları sil
DELETE FROM RefreshTokens
WHERE revoked = TRUE
   OR expires_at < DATE_SUB(NOW(), INTERVAL 7 DAY);
```

---

## 5. Şifre Politikası

### 5.1 Kurallar

| Kural | Minimum Değer |
|-------|---------------|
| Uzunluk | 8 karakter |
| Büyük harf | En az 1 |
| Rakam | En az 1 |
| Özel karakter | En az 1 (`!@#$%^&*`) |
| Kullanıcı adı içeremez | ✅ |
| Son 3 şifre tekrar edemez | ✅ |

### 5.2 Validasyon

```python
import re

def validate_password(password, username=''):
    errors = []
    if len(password) < 8:
        errors.append('En az 8 karakter olmalıdır')
    if not re.search(r'[A-Z]', password):
        errors.append('En az 1 büyük harf içermelidir')
    if not re.search(r'\d', password):
        errors.append('En az 1 rakam içermelidir')
    if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
        errors.append('En az 1 özel karakter içermelidir')
    if username and username.lower() in password.lower():
        errors.append('Kullanıcı adını içeremez')
    return errors
```

---

## 6. Role-Based Access Control (RBAC)

### 3.1 Roller

| Rol | Açıklama | Yetki Seviyesi |
|-----|----------|----------------|
| `admin` | Sistem yöneticisi | Tam erişim |
| `operator` | Operatör | CRUD + dashboard, konum güncelleme yok |
| `viewer` | İzleyici | Sadece okuma |

### 3.2 Yetki Matrisi

| Endpoint | admin | operator | viewer |
|----------|-------|----------|--------|
| GET /api/trucks | ✅ | ✅ | ✅ |
| POST /api/trucks | ✅ | ✅ | ❌ |
| DELETE /api/trucks | ✅ | ❌ | ❌ |
| GET /api/dashboard | ✅ | ✅ | ✅ |
| POST /api/assignments | ✅ | ✅ | ❌ |
| POST /api/routes/generate | ✅ | ✅ | ❌ |
| GET /api/trucks/location | ✅ | ✅ | ✅ |
| POST /api/trucks/location/update | ✅ | ❌ | ❌ |

### 3.3 Yetki Kontrolü

```python
def role_required(*roles):
    """Rol bazlı erişim kontrolü decorator'ı."""
    def decorator(f):
        @wraps(f)
        @jwt_required
        def decorated(*args, **kwargs):
            if request.user_role not in roles:
                return jsonify({'error': 'Yetersiz yetki'}), 403
            return f(*args, **kwargs)
        return decorated
    return decorator

# Kullanım
@app.route('/api/trucks', methods=['DELETE'])
@role_required('admin')
def delete_truck():
    ...
```

---

## 4. Input Validation

### 4.1 Backend Validasyon

```python
def validate_truck_input(data):
    """Kamyon verisi validasyonu."""
    errors = []

    if not data.get('plate'):
        errors.append('Plaka alanı zorunludur')
    elif len(data['plate']) > 20:
        errors.append('Plaka max 20 karakter olabilir')

    if not data.get('model'):
        errors.append('Model alanı zorunludur')

    capacity = data.get('capacity')
    if capacity is None:
        errors.append('Kapasite alanı zorunludur')
    elif not isinstance(capacity, int) or capacity <= 0:
        errors.append('Kapasite pozitif bir sayı olmalıdır')

    valid_statuses = ['active', 'idle', 'maintenance', 'broken']
    status = data.get('status', 'idle')
    if status not in valid_statuses:
        errors.append(f'Geçersiz durum: {status}')

    return errors
```

### 4.2 SQL Injection Koruması

```python
# ❌ YANLIŞ – SQL Injection'a açık
query = f"SELECT * FROM Trucks WHERE plate = '{plate}'"

# ✅ DOĞRU – Parameterized query (SQLAlchemy)
truck = Truck.query.filter_by(plate=plate).first()

# ✅ DOĞRU – Raw query ile parametre
db.session.execute(text("SELECT * FROM Trucks WHERE plate = :plate"), {'plate': plate})
```

### 4.3 XSS Koruması

```python
from markupsafe import escape

# Tüm kullanıcı girdilerini escape et
safe_name = escape(user_input_name)
```

---

## 5. CORS Yapılandırması

```python
from flask_cors import CORS

# Development
CORS(app, origins=['http://localhost:8080'])

# Production
CORS(app, origins=[
    'https://your-domain.com',
    'https://www.your-domain.com'
])
```

---

## 6. HTTPS Yapılandırması

### Nginx SSL

```nginx
server {
    listen 443 ssl;
    server_name your-domain.com;

    ssl_certificate /etc/nginx/ssl/cert.pem;
    ssl_certificate_key /etc/nginx/ssl/key.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;

    # HSTS
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
}

# HTTP → HTTPS yönlendirme
server {
    listen 80;
    server_name your-domain.com;
    return 301 https://$host$request_uri;
}
```

---

## 7. Rate Limiting

```python
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

limiter = Limiter(
    app=app,
    key_func=get_remote_address,
    default_limits=["100 per minute"]
)

# Özel limitler
@app.route('/api/auth/login', methods=['POST'])
@limiter.limit("5 per minute")
def login():
    ...

@app.route('/api/routes/generate', methods=['POST'])
@limiter.limit("10 per minute")
def generate_route():
    ...
```

---

## 8. Veritabanı Güvenliği

### Minimum Yetki Prensibi

```sql
-- Uygulama kullanıcısı (sınırlı yetki)
CREATE USER 'app_user'@'%' IDENTIFIED BY 'strong-password';
GRANT SELECT, INSERT, UPDATE, DELETE ON akilli_belediye.* TO 'app_user'@'%';

-- Admin kullanıcısı (migration için)
CREATE USER 'admin_user'@'localhost' IDENTIFIED BY 'admin-password';
GRANT ALL PRIVILEGES ON akilli_belediye.* TO 'admin_user'@'localhost';

FLUSH PRIVILEGES;
```

### Şifre Hashleme

```python
from werkzeug.security import generate_password_hash, check_password_hash

# Kayıt
hashed = generate_password_hash(password, method='pbkdf2:sha256', salt_length=16)

# Doğrulama
is_valid = check_password_hash(stored_hash, input_password)
```

---

## 9. Güvenlik Başlıkları

```python
@app.after_request
def set_security_headers(response):
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    response.headers['Content-Security-Policy'] = "default-src 'self'"
    response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
    return response
```

---

## 10. Logging & Audit

```python
import logging

# Yapılandırma
logging.basicConfig(
    filename='app.log',
    level=logging.INFO,
    format='%(asctime)s %(levelname)s %(name)s : %(message)s'
)

# Audit log
def log_action(user_id, action, resource, details=None):
    logging.info(f"AUDIT | user={user_id} | action={action} | resource={resource} | details={details}")
```

### Log Formatı

```
2026-05-15 14:30:00 INFO AUDIT | user=1 | action=CREATE | resource=truck | details=plate=34ABC123
2026-05-15 14:31:00 INFO AUDIT | user=1 | action=DELETE | resource=truck | details=truck_id=5
2026-05-15 14:32:00 WARNING AUDIT | user=3 | action=UNAUTHORIZED | resource=truck_delete | details=role=operator
```
