# 🧠 Sistem Mimarisi – ARCHITECTURE.md

## 1. Genel Bakış

Akıllı Belediye Çöp Kamyonu Takip Sistemi, **katmanlı mimari (Layered Architecture)** prensibiyle tasarlanmıştır. Her katman belirli bir sorumluluğa sahiptir ve katmanlar arası iletişim yalnızca tanımlı arayüzler üzerinden gerçekleşir.

```
┌─────────────────────────────────────────────┐
│              FRONTEND LAYER                 │
│   (HTML5 + Bootstrap + Leaflet.js + JS)     │
├─────────────────────────────────────────────┤
│               REST API LAYER                │
│         (Flask Blueprints / JSON)           │
├─────────────────────────────────────────────┤
│           BUSINESS LOGIC LAYER              │
│       (Services / GPS Simulation)           │
├─────────────────────────────────────────────┤
│             DATA ACCESS LAYER               │
│        (SQLAlchemy ORM / Models)            │
├─────────────────────────────────────────────┤
│             DATABASE LAYER                  │
│              (MySQL 8.0)                    │
├─────────────────────────────────────────────┤
│           EXTERNAL SERVICES                 │
│   (OpenRouteService / OpenStreetMap)        │
└─────────────────────────────────────────────┘
```

---

## 2. Katman Sorumlulukları

### 2.1 Frontend Layer
- **8 sayfa**: Login, Dashboard, Harita, Yönetim Paneli, Şoför Paneli, Raporlar, Kullanıcı Yönetimi, Profil
- Rol bazlı sayfa erişim kontrolü (`auth.js` ile her sayfada JWT doğrulama)
- Harita görselleştirme (Leaflet.js + OpenStreetMap tiles)
- GPS animasyonu ve marker yönetimi
- Backend ile Fetch API üzerinden iletişim

### 2.2 REST API Layer
- Flask Blueprint'ler ile modüler endpoint yönetimi
- **JWT Authentication**: Her korumalı endpoint'te `@jwt_required` decorator
- **RBAC**: `@role_required('admin', 'operator')` ile rol bazlı erişim
- JSON request/response formatı (standart `{success, data, message}` yapısı)
- Input validasyonu ve hata yönetimi
- CORS politikası yönetimi
- Rate limiting (flask-limiter)

### 2.3 Business Logic Layer
- Rota üretim servisi (OpenRouteService entegrasyonu)
- GPS simülasyon motoru
- Analiz ve metrik hesaplamaları
- Atama iş kuralları doğrulaması

### 2.4 Data Access Layer
- SQLAlchemy ORM modelleri
- Veritabanı CRUD operasyonları
- İlişki yönetimi (foreign keys, joins)
- Transaction yönetimi

### 2.5 Database Layer
- MySQL 8.0 ilişkisel veritabanı
- **9 tablo**: Users, RefreshTokens, LoginHistory, Trucks, Drivers, Routes, Assignments, TruckLocations, Collections
- Indeksleme, constraint ve partition yönetimi

### 2.6 External Services
- **OpenRouteService**: Rota koordinat dizisi üretimi
- **OpenStreetMap**: Harita tile servisi

---

## 3. Bileşen Diyagramı

```
┌─────────────┐     HTTPS/JSON     ┌──────────────────────────────────┐
│   Browser    │ ◄────────────────► │          Flask App               │
│  (Frontend)  │                    │                                  │
│              │  Bearer JWT Token  ├── auth_routes.py   (login/logout)│
│ 8 Sayfa:     │ ──────────────────►├── user_routes.py   (admin only)  │
│ login        │                    ├── truck_routes.py                │
│ index        │                    ├── driver_routes.py               │
│ map          │                    ├── route_routes.py                │
│ management   │                    ├── assignment_routes.py           │
│ driver-dash  │                    ├── gps_routes.py                  │
│ reports      │                    ├── collection_routes.py           │
│ users        │                    ├── report_routes.py               │
│ profile      │                    └── health_routes.py               │
└──────┬───────┘                             │                         │
       │                            ┌────────┴──────┐                  │
       │                            │   Services    │                  │
       │                            ├───────────────┤                  │
       │                            │ auth_service  │                  │
       │                            │ route_service │──► OpenRouteService
       │                            │ gps_service   │                  │
       │                            │ analytics_svc │                  │
       │                            └────────┬──────┘                  │
       │                                     │                         │
       │                            ┌────────┴──────┐                  │
       │                            │  SQLAlchemy   │                  │
       │                            │  ORM Models   │                  │
       │                            └────────┬──────┘                  │
       │                                     │                         │
       │                            ┌────────┴──────┐                  │
OpenStreetMap ◄──── Tile Request    │   MySQL 8.0   │                  │
                                    │  (9 tablo)    │                  │
                                    └───────────────┘                  │
```

---

## 4. Veri Akış Diyagramları

### 4.1 Kamyon Konum Güncelleme Akışı

```
Frontend Timer (2s)
    │
    ▼
GET /api/trucks/location ──► gps_service.get_current_position()
    │                              │
    │                              ▼
    │                    route_coordinates[index]
    │                              │
    │                              ▼
    │                    TruckLocations.insert()
    │                              │
    ◄──────────── JSON Response ◄──┘
    │
    ▼
marker.setLatLng([lat, lng])
```

### 4.2 Rota Üretim Akışı

```
Management Panel
    │
    ▼
POST /api/routes/generate
    │ { start: [lat,lng], end: [lat,lng] }
    │
    ▼
route_service.generate_route()
    │
    ▼
OpenRouteService API ──► coordinate_array[]
    │
    ▼
Routes.insert() ──► route_id
    │
    ▼
JSON Response { route_id, coordinates, distance }
```

### 4.3 Atama Akışı

```
POST /api/assignments
    │ { truck_id, driver_id, route_id, date }
    │
    ▼
Validation
    ├── truck_id EXISTS?
    ├── driver_id EXISTS?
    ├── route_id EXISTS?
    └── truck available?
    │
    ▼
Assignments.insert()
    │
    ▼
JSON Response { assignment_id, status: "created" }
```

---

## 5. Deployment Mimarisi

### 5.1 Development

```
localhost:8080 (Frontend)  ──►  localhost:5000 (Flask)  ──►  localhost:3306 (MySQL)
```

### 5.2 Production (Docker)

```
┌──────────────────────────────────────────────────┐
│                   Docker Host                     │
│                                                   │
│  ┌─────────┐    ┌─────────────┐    ┌──────────┐  │
│  │  Nginx   │───►│  Gunicorn   │───►│  MySQL   │  │
│  │  :80/443 │    │  (Flask)    │    │  :3306   │  │
│  │          │    │  :5000      │    │          │  │
│  └─────────┘    └─────────────┘    └──────────┘  │
│       │                                           │
│       ▼                                           │
│  Static Files (Frontend)                          │
└──────────────────────────────────────────────────┘
```

### 5.3 Cloud Deployment

```
                    ┌───────────────┐
                    │   CDN / Edge  │
                    │  (Frontend)   │
                    └───────┬───────┘
                            │
                    ┌───────┴───────┐
                    │  API Gateway  │
                    │  / Load Bal.  │
                    └───────┬───────┘
                            │
               ┌────────────┼────────────┐
               ▼            ▼            ▼
          ┌─────────┐ ┌─────────┐ ┌─────────┐
          │ Flask-1  │ │ Flask-2  │ │ Flask-3  │
          └────┬─────┘ └────┬─────┘ └────┬─────┘
               └────────────┼────────────┘
                            ▼
                    ┌───────────────┐
                    │  MySQL (RDS)  │
                    │  Primary +    │
                    │  Read Replica │
                    └───────────────┘
```

---

## 6. Teknoloji Karar Matrisi

| Karar | Seçenek | Neden |
|-------|---------|-------|
| Backend Framework | Flask | Hafif, Python ekosistemi, hızlı prototipleme |
| ORM | SQLAlchemy | Python standartı, güçlü ilişki yönetimi |
| Veritabanı | MySQL 8.0 | İlişkisel model uygunluğu, yaygın destek |
| Harita | Leaflet.js | Açık kaynak, hafif, mobil uyumlu |
| Tile Provider | OpenStreetMap | Ücretsiz, güvenilir |
| Rota API | OpenRouteService | Ücretsiz tier, açık kaynak |
| UI Framework | Bootstrap 5 | Hızlı geliştirme, responsive |
| WSGI Server | Gunicorn | Production-grade, process yönetimi |

---

## 7. Hata Yönetimi Stratejisi

```python
# Katmanlı hata yönetimi
Frontend  → try/catch + kullanıcı bildirimi
API       → HTTP status codes + JSON error body
Service   → Custom exceptions + logging
Database  → SQLAlchemy exception handling + rollback
```

### HTTP Status Code Kullanımı

| Code | Kullanım |
|------|----------|
| 200 | Başarılı GET/PUT |
| 201 | Başarılı POST (kayıt oluşturma) |
| 400 | Geçersiz istek (validation hatası) |
| 401 | Kimlik doğrulama hatası (token eksik/geçersiz) |
| 403 | Yetersiz yetki (rol uyuşmazlığı) |
| 404 | Kaynak bulunamadı |
| 409 | Çakışma (duplicate kayıt) |
| 423 | Hesap kilitli (brute-force koruması) |
| 500 | Sunucu hatası |

---

## 8. Performans Stratejisi

- **Veritabanı indeksleme**: Sık sorgulanan alanlarda index
- **Connection pooling**: SQLAlchemy pool_size ayarı
- **GPS log temizleme**: 30 günden eski loglar arşivleme
- **Frontend cache**: Tile cache, API response cache
- **Lazy loading**: Harita marker'ları viewport bazlı yükleme
