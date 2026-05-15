# 📦 Deployment Kılavuzu – DEPLOYMENT.md

## 1. Genel Bakış

Bu döküman, Akıllı Belediye Çöp Kamyonu Takip Sistemi'nin **production ortamına dağıtımı** için gereken tüm adımları kapsar.

### Deployment Seçenekleri

| Yöntem | Karmaşıklık | Önerilen Ortam |
|--------|-------------|----------------|
| Docker Compose | ⭐⭐ | Development / Staging |
| Cloud (Railway + PlanetScale) | ⭐⭐⭐ | Production |
| VPS (Manuel) | ⭐⭐⭐⭐ | Production (tam kontrol) |

---

## 2. Docker Compose ile Deployment

### 2.1 Dockerfile (Backend)

```dockerfile
# backend/Dockerfile
FROM python:3.10-slim

WORKDIR /app

# Sistem bağımlılıkları
RUN apt-get update && apt-get install -y \
    gcc \
    default-libmysqlclient-dev \
    && rm -rf /var/lib/apt/lists/*

# Python bağımlılıkları
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Uygulama kodu
COPY . .

# Gunicorn ile çalıştır
EXPOSE 5000
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "4", "--timeout", "120", "wsgi:app"]
```

### 2.2 docker-compose.yml

```yaml
version: '3.8'

services:
  # MySQL Veritabanı
  db:
    image: mysql:8.0
    container_name: akilli_belediye_db
    restart: always
    environment:
      MYSQL_ROOT_PASSWORD: ${MYSQL_ROOT_PASSWORD}
      MYSQL_DATABASE: akilli_belediye
      MYSQL_USER: ${MYSQL_USER}
      MYSQL_PASSWORD: ${MYSQL_PASSWORD}
    ports:
      - "3306:3306"
    volumes:
      - mysql_data:/var/lib/mysql
      - ./database/schema.sql:/docker-entrypoint-initdb.d/01-schema.sql
      - ./database/seed.sql:/docker-entrypoint-initdb.d/02-seed.sql
    healthcheck:
      test: ["CMD", "mysqladmin", "ping", "-h", "localhost"]
      interval: 10s
      timeout: 5s
      retries: 5

  # Flask Backend
  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    container_name: akilli_belediye_api
    restart: always
    environment:
      FLASK_ENV: production
      DATABASE_URL: mysql+pymysql://${MYSQL_USER}:${MYSQL_PASSWORD}@db:3306/akilli_belediye
      SECRET_KEY: ${SECRET_KEY}
      ORS_API_KEY: ${ORS_API_KEY}
    ports:
      - "5000:5000"
    depends_on:
      db:
        condition: service_healthy

  # Nginx (Frontend + Reverse Proxy)
  nginx:
    image: nginx:alpine
    container_name: akilli_belediye_web
    restart: always
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./frontend:/usr/share/nginx/html:ro
      - ./nginx/nginx.conf:/etc/nginx/conf.d/default.conf:ro
      - ./nginx/ssl:/etc/nginx/ssl:ro
    depends_on:
      - backend

volumes:
  mysql_data:
    driver: local
```

### 2.3 Nginx Yapılandırması

```nginx
# nginx/nginx.conf
server {
    listen 80;
    server_name localhost;

    # Frontend statik dosyaları
    location / {
        root /usr/share/nginx/html;
        index index.html;
        try_files $uri $uri/ /index.html;
    }

    # Backend API proxy
    location /api/ {
        proxy_pass http://backend:5000/api/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 300s;
    }

    # Gzip sıkıştırma
    gzip on;
    gzip_types text/plain text/css application/json application/javascript;
    gzip_min_length 1000;
}
```

### 2.4 Başlatma Komutları

```bash
# .env dosyasını oluştur
cp .env.example .env
# .env dosyasını düzenle

# Tüm servisleri başlat
docker-compose up -d

# Logları izle
docker-compose logs -f

# Durumu kontrol et
docker-compose ps

# Durdur
docker-compose down

# Veritabanı dahil temizle
docker-compose down -v
```

---

## 3. Cloud Deployment

### 3.1 Backend → Railway

```bash
# Railway CLI kurulumu
npm install -g @railway/cli

# Giriş yap
railway login

# Proje oluştur
railway init

# Backend deploy
cd backend
railway up

# Ortam değişkenlerini ayarla
railway variables set SECRET_KEY=your-secret-key
railway variables set ORS_API_KEY=your-ors-key
railway variables set DATABASE_URL=mysql://user:pass@host:3306/db
```

**railway.toml:**
```toml
[build]
builder = "NIXPACKS"

[deploy]
startCommand = "gunicorn --bind 0.0.0.0:$PORT --workers 4 wsgi:app"
healthcheckPath = "/api/health"
healthcheckTimeout = 300
restartPolicyType = "ON_FAILURE"
restartPolicyMaxRetries = 3
```

### 3.2 Database → PlanetScale

```bash
# PlanetScale CLI
pscale auth login
pscale database create akilli-belediye --region eu-west
pscale branch create akilli-belediye main

# Şema uygulama
pscale shell akilli-belediye main < database/schema.sql

# Connection string al
pscale connect akilli-belediye main --port 3307
```

### 3.3 Frontend → Vercel

```bash
# Vercel CLI
npm install -g vercel

# Deploy
cd frontend
vercel --prod
```

**vercel.json:**
```json
{
  "rewrites": [
    {
      "source": "/api/:path*",
      "destination": "https://your-backend.railway.app/api/:path*"
    }
  ],
  "headers": [
    {
      "source": "/(.*)",
      "headers": [
        { "key": "X-Content-Type-Options", "value": "nosniff" },
        { "key": "X-Frame-Options", "value": "DENY" }
      ]
    }
  ]
}
```

---

## 4. Ortam Değişkenleri Yapılandırması

### .env.example

```env
# Flask
FLASK_ENV=production
SECRET_KEY=change-this-to-a-random-secret-key

# MySQL
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=akilli_belediye_user
MYSQL_PASSWORD=strong-password-here
MYSQL_DATABASE=akilli_belediye
MYSQL_ROOT_PASSWORD=root-password-here
DATABASE_URL=mysql+pymysql://akilli_belediye_user:strong-password@localhost:3306/akilli_belediye

# OpenRouteService
ORS_API_KEY=your-openrouteservice-api-key

# JWT (zorunlu)
JWT_SECRET_KEY=jwt-secret-key-min-32-chars-change-this

# CORS
CORS_ORIGINS=http://localhost:8080,https://your-domain.com
```

---

## 5. Production Kontrol Listesi

### Güvenlik
- [ ] `SECRET_KEY` rastgele ve güçlü bir değerle değiştirildi
- [ ] `DEBUG=False` ayarlandı
- [ ] CORS origins sadece izin verilen domainler
- [ ] MySQL kullanıcısı minimum yetkilere sahip
- [ ] SSL/TLS sertifikası yapılandırıldı
- [ ] Rate limiting aktif

### Veritabanı
- [ ] Schema migration uygulandı
- [ ] Seed data yüklendi
- [ ] Backup stratejisi belirlendi
- [ ] Connection pooling yapılandırıldı
- [ ] Indeksler oluşturuldu

### Monitoring
- [ ] Health check endpoint aktif (`GET /api/health`)
- [ ] Loglama yapılandırması (dosya/servis)
- [ ] Error tracking (Sentry/benzeri)
- [ ] Uptime monitoring

### Performans
- [ ] Gunicorn worker sayısı ayarlandı (CPU × 2 + 1)
- [ ] Nginx gzip aktif
- [ ] Statik dosyalar cache header'lı
- [ ] Veritabanı connection pool boyutu optimize

---

## 6. SSL Sertifikası (Let's Encrypt / Certbot)

```bash
# Certbot kurulumu (Ubuntu)
apt-get install certbot python3-certbot-nginx

# Sertifika al
certbot --nginx -d your-domain.com -d www.your-domain.com

# Otomatik yenileme (cron)
0 12 * * * /usr/bin/certbot renew --quiet
```

---

## 7. Veritabanı Migration Stratejisi

Schema değişikliklerini güvenle production'a uygulamak için:

```bash
# 1. Mevcut şemayı yedekle
mysqldump -u root -p akilli_belediye > backup_pre_migration.sql

# 2. Migration SQL'i yaz (örnek: yeni kolon ekleme)
# ALTER TABLE Trucks ADD COLUMN fuel_level FLOAT DEFAULT 100;

# 3. Staging'de test et
mysql -u root -p akilli_belediye_staging < migration_v2.sql

# 4. Production'a uygula (düşük trafik saatinde)
mysql -u root -p akilli_belediye < migration_v2.sql
```

**Migration dosyaları:** `database/migrations/` klasöründe `vX_description.sql` formatında sakla.

---

## 8. Log Rotation

```bash
# /etc/logrotate.d/akilli-belediye
/var/log/akilli-belediye/*.log {
    daily
    missingok
    rotate 30
    compress
    delaycompress
    notifempty
    create 0640 www-data adm
    sharedscripts
    postrotate
        systemctl reload gunicorn
    endscript
}
```

---

## 9. Backend Requirements

### requirements.txt

```txt
Flask==3.0.3
Flask-CORS==4.0.1
Flask-SQLAlchemy==3.1.1
Flask-Limiter==3.5.0
PyMySQL==1.1.1
cryptography==42.0.8
MarkupSafe==2.1.5
gunicorn==22.0.0
python-dotenv==1.0.1
requests==2.32.3
PyJWT==2.8.0
Werkzeug==3.0.3
```

---

## 7. Health Check

```python
# backend/routes/health.py
@app.route('/api/health')
def health_check():
    try:
        db.session.execute(text('SELECT 1'))
        return jsonify({
            'status': 'healthy',
            'database': 'connected',
            'timestamp': datetime.utcnow().isoformat()
        }), 200
    except Exception as e:
        return jsonify({
            'status': 'unhealthy',
            'error': str(e)
        }), 503
```

---

## 8. Backup Stratejisi

### Otomatik Backup (Cron)

```bash
# Her gün gece 02:00'de backup
0 2 * * * mysqldump -u root -p akilli_belediye | gzip > /backups/akilli_belediye_$(date +\%Y\%m\%d).sql.gz

# 30 günden eski backupları sil
0 3 * * * find /backups -name "*.sql.gz" -mtime +30 -delete
```

### Restore

```bash
gunzip < backup_20260515.sql.gz | mysql -u root -p akilli_belediye
```
