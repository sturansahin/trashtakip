# 👥 Kullanıcı Rolleri & Yetki Sistemi – USERS_AND_ROLES.md

## 1. Kullanıcı Tipleri

Sistem 4 farklı kullanıcı rolüne sahiptir. Her rol farklı bir arayüze ve farklı API yetkilerine sahiptir.

```
┌─────────────────────────────────────────────────────────┐
│                  KULLANICI HİYERARŞİSİ                   │
│                                                           │
│   👑 Admin          → Tam sistem yönetimi                 │
│   🧑‍💼 Operator       → Atama & yönetim işlemleri           │
│   🚛 Driver (Şoför) → Kendi görevi & toplama kaydı       │
│   👁️ Viewer         → Salt okunur izleme                  │
└─────────────────────────────────────────────────────────┘
```

---

## 2. Rol Detayları

### 2.1 👑 Admin (Sistem Yöneticisi)

**Kimdir?** Belediye IT yöneticisi veya sistem sorumlusu.

**Yetkiler:**
- Tüm CRUD işlemleri
- Kullanıcı yönetimi (oluştur, düzenle, sil, şifre sıfırla)
- Sistem ayarları
- Audit log görüntüleme
- Tüm raporlara erişim
- Araç silme / rota silme
- Şoför aktiflik durumu değiştirme

**Giriş Paneli:** `/login.html` → `/index.html` (Admin Dashboard)

---

### 2.2 🧑‍💼 Operator (Operatör / Filo Yöneticisi)

**Kimdir?** Çöp toplama operasyonlarını günlük yöneten belediye personeli.

**Yetkiler:**
- Kamyon ekleme ve güncelleme (silme yok)
- Şoför ekleme ve güncelleme (silme yok)
- Rota oluşturma
- Atama oluşturma ve güncelleme
- Dashboard görüntüleme
- Harita izleme
- Raporlar görüntüleme

**Giriş Paneli:** `/login.html` → `/index.html` (Operator Dashboard)

---

### 2.3 🚛 Driver (Şoför)

**Kimdir?** Çöp toplama aracını kullanan sürücü.

**Yetkiler:**
- Kendi bugünkü görevini görme
- Kendi rota detayını görme
- Çöp toplama verisi girme (kg)
- Kendi geçmiş görevlerini listeleme
- Kendi profilini görme
- Durum güncellemesi yapma (görev başladı / bitti)

**Erişimi OLMAYAN şeyler:**
- Başka şoförlerin verileri
- Yönetim paneli
- Araç/şoför ekleme
- Harita (tam sistem)
- Raporlar

**Giriş Paneli:** `/login.html` → `/driver-dashboard.html`

---

### 2.4 👁️ Viewer (İzleyici / Müdür)

**Kimdir?** Belediye müdürü, denetçi veya salt izleme yetkili personel.

**Yetkiler:**
- Dashboard görüntüleme (read-only)
- Harita izleme (read-only)
- Tüm raporları görüntüleme
- Araç/şoför/rota listelerini görme

**Erişimi OLMAYAN şeyler:**
- Herhangi bir veri oluşturma/güncelleme/silme işlemi
- Kullanıcı yönetimi

**Giriş Paneli:** `/login.html` → `/index.html` (Viewer Dashboard – edit butonları gizli)

---

## 3. Yetki Matrisi

### 3.1 Panel Erişimi

| Panel | Admin | Operator | Driver | Viewer |
|-------|-------|----------|--------|--------|
| Login | ✅ | ✅ | ✅ | ✅ |
| Dashboard (`index.html`) | ✅ | ✅ | ❌ | ✅ |
| Harita (`map.html`) | ✅ | ✅ | ❌ | ✅ |
| Yönetim (`management.html`) | ✅ | ✅ | ❌ | ❌ |
| Şoför Paneli (`driver-dashboard.html`) | ❌ | ❌ | ✅ | ❌ |
| Raporlar (`reports.html`) | ✅ | ✅ | ❌ | ✅ |
| Kullanıcı Yönetimi (`users.html`) | ✅ | ❌ | ❌ | ❌ |
| Profil (`profile.html`) | ✅ | ✅ | ✅ | ✅ |

---

### 3.2 API Yetki Matrisi

| Endpoint | Admin | Operator | Driver | Viewer |
|----------|-------|----------|--------|--------|
| `GET /api/trucks` | ✅ | ✅ | ❌ | ✅ |
| `POST /api/trucks` | ✅ | ✅ | ❌ | ❌ |
| `PUT /api/trucks/:id` | ✅ | ✅ | ❌ | ❌ |
| `DELETE /api/trucks` | ✅ | ❌ | ❌ | ❌ |
| `GET /api/drivers` | ✅ | ✅ | ❌ | ✅ |
| `POST /api/drivers` | ✅ | ✅ | ❌ | ❌ |
| `DELETE /api/drivers` | ✅ | ❌ | ❌ | ❌ |
| `GET /api/routes` | ✅ | ✅ | ✅* | ✅ |
| `POST /api/routes/generate` | ✅ | ✅ | ❌ | ❌ |
| `DELETE /api/routes` | ✅ | ❌ | ❌ | ❌ |
| `GET /api/assignments` | ✅ | ✅ | ✅* | ✅ |
| `POST /api/assignments` | ✅ | ✅ | ❌ | ❌ |
| `PUT /api/assignments/:id/status` | ✅ | ✅ | ✅* | ❌ |
| `GET /api/trucks/location` | ✅ | ✅ | ❌ | ✅ |
| `POST /api/trucks/location/update` | ✅ | ❌ | ❌ | ❌ |
| `POST /api/collections` | ✅ | ✅ | ✅* | ❌ |
| `GET /api/dashboard/stats` | ✅ | ✅ | ❌ | ✅ |
| `GET /api/reports/*` | ✅ | ✅ | ❌ | ✅ |
| `GET /api/users` | ✅ | ❌ | ❌ | ❌ |
| `POST /api/users` | ✅ | ❌ | ❌ | ❌ |
| `DELETE /api/users` | ✅ | ❌ | ❌ | ❌ |
| `GET /api/profile` | ✅ | ✅ | ✅ | ✅ |
| `PUT /api/profile` | ✅ | ✅ | ✅ | ✅ |

> ✅* → Sadece kendi kaydı için (driver_id filtreli)

---

## 4. Kullanıcı Oturumu Akışı

```
login.html
    │
    ▼
POST /api/auth/login { username, password }
    │
    ├─► 401 Unauthorized → Hata mesajı göster
    │
    └─► 200 OK { access_token, refresh_token, role, name }
            │
            ├── role == 'admin'    → /index.html
            ├── role == 'operator' → /index.html
            ├── role == 'driver'   → /driver-dashboard.html
            └── role == 'viewer'   → /index.html (read-only)
```

---

## 5. Token Yenileme Akışı

```
API İsteği
    │
    ▼
401 Token Expired?
    │
    ▼
POST /api/auth/refresh { refresh_token }
    │
    ├─► 401 → logout() → login.html
    │
    └─► 200 → { new_access_token }
            → Orijinal isteği tekrar yap
```

---

## 6. Şoför – Driver Kaydı İlişkisi

Şoför kullanıcıları `Users` tablosunda **ve** `Drivers` tablosunda kayıtlı olur. İkisi `driver_id` üzerinden ilişkilendirilir:

```
Users (user_id=5, role='driver', driver_id=3)
    │
    └──► Drivers (driver_id=3, name='Ahmet Yılmaz')
              │
              └──► Assignments (driver_id=3, ...)
```

Bu sayede şoför giriş yaptığında:
1. `Users` tablosundan kimlik doğrulanır
2. `driver_id` ile ilgili tüm atamalar çekilir
3. Sadece kendi verileri gösterilir

---

## 7. Varsayılan Kullanıcılar (Seed Data)

| Username | Şifre | Rol | Açıklama |
|----------|-------|-----|----------|
| `admin` | `Admin@2026!` | admin | Sistem yöneticisi |
| `operator1` | `Ops@2026!` | operator | Filo operatörü |
| `driver1` | `Driver@2026!` | driver | Ahmet Yılmaz şoförü |
| `viewer1` | `View@2026!` | viewer | Müdür izleme hesabı |

> ⚠️ Şifreler production'da mutlaka değiştirilmelidir.
