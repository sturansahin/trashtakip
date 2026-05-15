# 📝 Değişiklik Günlüğü – CHANGELOG.md

Tüm önemli değişiklikler bu dosyada belgelenmiştir.
Format: [Semantic Versioning](https://semver.org/) — `MAJOR.MINOR.PATCH`

---

## [1.1.0] – 2026-05-15

### Eklendi
- 4 kullanıcı rolü: Admin, Operator, Driver, Viewer
- `login.html` – JWT tabanlı giriş sayfası
- `driver-dashboard.html` – Şoför paneli (görev görüntüleme, toplama kaydı)
- `reports.html` – Tarih ve ilçe bazlı analiz raporları
- `users.html` – Admin kullanıcı yönetim paneli
- `profile.html` – Profil ve şifre değiştirme
- `Users`, `RefreshTokens`, `LoginHistory` veritabanı tabloları
- JWT refresh token rotation ve blacklist sistemi
- Hesap kilitleme (5 başarısız deneme → 15 dk kilit)
- Şifre politikası validasyonu
- `/api/auth/*`, `/api/users/*`, `/api/reports/*`, `/api/driver/*` endpoint'leri
- `USERS_AND_ROLES.md`, `IMPLEMENTATION.md`, `TESTING.md` dökümanları
- Gerçek `backend/app.py`, `config.py`, `wsgi.py`, `requirements.txt` dosyaları
- `docker-compose.yml` ve `nginx/nginx.conf` gerçek dosyaları
- SSL/Certbot kurulum adımları (DEPLOYMENT.md)
- Migration stratejisi ve log rotation (DEPLOYMENT.md)

### Güncellendi
- `ARCHITECTURE.md`: 6 tablo → 9 tablo, auth katmanı eklendi
- `SECURITY.md`: Hesap kilitleme kodu, token rotation, şifre politikası
- `database/seed.sql`: Kullanıcı adları USERS_AND_ROLES.md ile tutarlı hale getirildi
- `backend/requirements.txt`: `flask-limiter`, `markupsafe`, `werkzeug` eklendi

---

## [1.0.0] – 2026-05-15

### Eklendi
- İlk sürüm
- Temel filo yönetim sistemi (kamyon, şoför, rota, atama)
- Leaflet.js harita entegrasyonu
- GPS simülasyon sistemi
- Dashboard metrikleri (Chart.js)
- OpenRouteService rota üretimi
- MySQL ilişkisel veritabanı (6 tablo)
- `ARCHITECTURE.md`, `DATABASE.md`, `API.md`, `FRONTEND.md`,
  `GPS_SIMULATION.md`, `DEPLOYMENT.md`, `SECURITY.md` dökümanları
