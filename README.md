# 🏛️ Akıllı Belediye – Çöp Kamyonu Takip Sistemi

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-3.x-lightgrey.svg)](https://flask.palletsprojects.com)
[![MySQL](https://img.shields.io/badge/MySQL-8.0-orange.svg)](https://mysql.com)
[![Leaflet](https://img.shields.io/badge/Leaflet-1.9-green.svg)](https://leafletjs.com)

Belediyelere ait çöp toplama araçlarının **gerçek zamanlı takibi**, **rota yönetimi**, **şoför-araç atamaları** ve **çöp toplama verisi analizi** işlemlerini sağlayan web tabanlı filo yönetim sistemi.

---

## 📋 İçindekiler

- [Özellikler](#-özellikler)
- [Teknoloji Yığını](#-teknoloji-yığını)
- [Proje Yapısı](#-proje-yapısı)
- [Hızlı Başlangıç](#-hızlı-başlangıç)
- [Ortam Değişkenleri](#-ortam-değişkenleri)
- [Dökümanlar](#-dökümanlar)
- [Lisans](#-lisans)

---

## ✨ Özellikler

- **🔐 Kimlik Doğrulama** – JWT tabanlı giriş sistemi, rol bazlı yönlendirme, hesap kilitleme
- **👥 4 Kullanıcı Rolü** – Admin, Operator, Driver (Şoför), Viewer
- **🚛 Araç Yönetimi** – Kamyon CRUD, durum takibi (aktif/bakımda/arızalı)
- **👨‍✈️ Şoför Yönetimi** – Kayıt, listeleme, ehliyet bilgisi, kullanıcı hesabıyla eşleştirme
- **🗺️ Rota Yönetimi** – OpenRouteService ile otomatik rota üretimi
- **📋 Atama Sistemi** – Şoför → Kamyon → Rota üçlü atama, iş kuralı kontrolü
- **📍 GPS Simülasyonu** – 2 saniye aralıklı gerçekçi konum simülasyonu, konum logları
- **🚛 Şoför Paneli** – Şoförlerin kendi görevlerini görüp toplama kaydı girebileceği özel panel
- **📊 Dashboard** – Aktif araç, günlük çöp, yakıt, arıza metrikleri ve grafikler
- **📈 Raporlar** – Tarih/ilçe bazlı analizler, Excel/PDF export
- **👥 Kullanıcı Yönetimi** – Admin paneli, şifre sıfırlama, giriş geçmişi

---

## 🛠 Teknoloji Yığını

| Katman | Teknoloji |
|--------|-----------|
| Backend | Python 3.10+, Flask 3.x, SQLAlchemy, PyMySQL |
| Frontend | HTML5, Bootstrap 5.3, Leaflet.js 1.9, Chart.js 4.x |
| Veritabanı | MySQL 8.0 |
| Dış Servis | OpenRouteService API, OpenStreetMap Tiles |
| Deployment | Docker, Gunicorn, Nginx |

---

## 📁 Proje Yapısı

```
databasepro/
├── backend/
│   ├── app.py
│   ├── config.py
│   ├── wsgi.py
│   ├── requirements.txt
│   ├── models/
│   ├── routes/
│   └── services/
├── frontend/
│   ├── login.html              ← GİRİŞ SAYFASI
│   ├── index.html              ← Dashboard
│   ├── map.html                ← Harita
│   ├── management.html         ← Yönetim Paneli
│   ├── reports.html            ← Raporlar
│   ├── users.html              ← Kullanıcı Yönetimi (Admin)
│   ├── profile.html            ← Profil
│   ├── driver-dashboard.html   ← Şoför Paneli
│   ├── css/
│   └── js/
├── database/
│   ├── schema.sql
│   └── seed.sql
├── docs/
│   ├── ARCHITECTURE.md
│   ├── DATABASE.md
│   ├── API.md
│   ├── FRONTEND.md
│   ├── GPS_SIMULATION.md
│   ├── DEPLOYMENT.md
│   ├── SECURITY.md
│   └── USERS_AND_ROLES.md     ← YENİ
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## 🚀 Hızlı Başlangıç

### Ön Gereksinimler
- Python 3.10+ | MySQL 8.0+ | OpenRouteService API Key

### Kurulum

```bash
# 1. Veritabanı
mysql -u root -p < database/schema.sql
mysql -u root -p akilli_belediye < database/seed.sql

# 2. Backend
cd backend
python -m venv venv && venv\Scripts\activate
pip install -r requirements.txt
cp ../.env.example .env   # düzenle
flask run --debug --port 5000

# 3. Frontend
cd frontend
python -m http.server 8080
# → http://localhost:8080
```

---

## 🔧 Ortam Değişkenleri

| Değişken | Açıklama | Zorunlu |
|----------|----------|---------|
| `SECRET_KEY` | Flask secret key | ✅ |
| `DATABASE_URL` | MySQL bağlantı URI | ✅ |
| `MYSQL_HOST` | MySQL sunucu adresi | ✅ |
| `MYSQL_USER` | MySQL kullanıcı adı | ✅ |
| `MYSQL_PASSWORD` | MySQL şifresi | ✅ |
| `MYSQL_DATABASE` | Veritabanı adı | ✅ |
| `ORS_API_KEY` | OpenRouteService API key | ✅ |
| `JWT_SECRET_KEY` | JWT şifreleme anahtarı | ⚠️ |

---

## 📖 Dökümanlar

| Döküman | Açıklama |
|---------|----------|
| [ARCHITECTURE.md](docs/ARCHITECTURE.md) | Sistem mimarisi ve bileşen diyagramları |
| [DATABASE.md](docs/DATABASE.md) | Veritabanı şeması (9 tablo), ER diyagramları |
| [API.md](docs/API.md) | REST API referans dökümanı (Auth dahil tüm endpoint'ler) |
| [FRONTEND.md](docs/FRONTEND.md) | Frontend mimarisi – 8 sayfa, rol bazlı erişim |
| [GPS_SIMULATION.md](docs/GPS_SIMULATION.md) | GPS simülasyon sistemi |
| [DEPLOYMENT.md](docs/DEPLOYMENT.md) | Production dağıtım kılavuzu |
| [SECURITY.md](docs/SECURITY.md) | Güvenlik politikaları, JWT, RBAC |
| [USERS_AND_ROLES.md](docs/USERS_AND_ROLES.md) | Kullanıcı rolleri & yetki matrisi |

---

## 📄 Lisans

MIT License – detaylar için [LICENSE](LICENSE) dosyasına bakınız.
