# 🌐 REST API Referans v2 – API.md

## 1. Genel Bilgiler

| Özellik | Değer |
|---------|-------|
| Base URL | `http://localhost:5000/api` |
| Format | JSON |
| Auth | JWT Bearer Token (zorunlu – login hariç) |
| CORS | Enabled |

### Ortak Response Formatı

```json
{ "success": true, "data": { ... }, "message": "İşlem başarılı" }
{ "success": false, "error": { "code": "VALIDATION_ERROR", "message": "..." } }
```

### HTTP Status Kodları

| Code | Anlam |
|------|-------|
| 200 | Başarılı okuma/güncelleme |
| 201 | Başarılı kayıt oluşturma |
| 400 | Geçersiz istek |
| 401 | Kimlik doğrulama hatası |
| 403 | Yetersiz yetki |
| 404 | Kaynak bulunamadı |
| 409 | Çakışma (duplicate) |
| 423 | Hesap kilitli |
| 500 | Sunucu hatası |

---

## 2. 🔐 Auth API

### `POST /api/auth/login`
Kullanıcı girişi. **Token gerektirmez.**

**Request Body:**
```json
{ "username": "admin", "password": "Admin@2026!" }
```

**Response (200):**
```json
{
  "success": true,
  "data": {
    "access_token": "eyJ...",
    "refresh_token": "eyJ...",
    "expires_in": 3600,
    "user": {
      "user_id": 1,
      "full_name": "Sistem Yöneticisi",
      "role": "admin",
      "driver_id": null
    }
  }
}
```

**Response (401):**
```json
{ "success": false, "error": { "code": "INVALID_CREDENTIALS", "message": "Kullanıcı adı veya şifre hatalı" } }
```

**Response (423):**
```json
{ "success": false, "error": { "code": "ACCOUNT_LOCKED", "message": "Hesabınız 14 dakika kilitli." } }
```

---

### `POST /api/auth/refresh`
Access token yenileme. **Refresh token ile.**

**Request Body:**
```json
{ "refresh_token": "eyJ..." }
```

**Response (200):**
```json
{ "success": true, "data": { "access_token": "eyJ...", "expires_in": 3600 } }
```

---

### `POST /api/auth/logout`
Oturumu kapat. Refresh token iptal edilir.

**Headers:** `Authorization: Bearer <access_token>`

**Response (200):**
```json
{ "success": true, "message": "Oturum kapatıldı" }
```

---

### `POST /api/auth/change-password`
Kendi şifresini değiştir. Tüm roller.

**Request Body:**
```json
{ "current_password": "...", "new_password": "...", "confirm_password": "..." }
```

**Validasyon:**
- Yeni şifre min 8 karakter, en az 1 büyük harf, 1 rakam, 1 özel karakter
- Onay şifresi eşleşmeli

---

### `POST /api/auth/forgot-password`
Şifre sıfırlama e-postası gönderir.

**Request Body:**
```json
{ "email": "ahmet@belediye.gov.tr" }
```

---

## 3. 👥 Users API (Sadece Admin)

### `GET /api/users`
Tüm kullanıcıları listeler.

**Query Params:** `role`, `active`, `page`, `per_page`

**Response (200):**
```json
{
  "success": true,
  "data": {
    "users": [
      {
        "user_id": 1, "username": "admin", "full_name": "Sistem Yöneticisi",
        "email": "admin@belediye.gov.tr", "role": "admin",
        "driver_id": null, "is_active": true,
        "last_login_at": "2026-05-15T14:30:00Z", "created_at": "2026-01-01T00:00:00Z"
      }
    ],
    "total": 11, "page": 1, "per_page": 20
  }
}
```

---

### `POST /api/users`
Yeni kullanıcı oluştur. **Admin only.**

**Request Body:**
```json
{
  "username": "driver_new",
  "password": "Temp@2026!",
  "full_name": "Yeni Şoför",
  "email": "yeni@belediye.gov.tr",
  "role": "driver",
  "driver_id": 6
}
```

| Alan | Zorunlu | Kural |
|------|---------|-------|
| `username` | ✅ | Benzersiz, 3-50 karakter |
| `password` | ✅ | Min 8 kar., büyük+rakam+özel |
| `full_name` | ✅ | Max 100 karakter |
| `email` | ❌ | Benzersiz, geçerli format |
| `role` | ✅ | admin/operator/driver/viewer |
| `driver_id` | ⚠️ | role=driver ise zorunlu |

---

### `PUT /api/users/:id`
Kullanıcı bilgilerini güncelle. **Admin only.**

```json
{ "full_name": "Ahmet Yılmaz", "email": "...", "role": "operator", "is_active": true }
```

---

### `POST /api/users/:id/reset-password`
Şifre sıfırla. **Admin only.** Yeni geçici şifre gönderir.

```json
{ "new_password": "NewTemp@2026!" }
```

---

### `DELETE /api/users/:id`
Kullanıcıyı sil. **Admin only.** Admin kendini silemez.

---

### `GET /api/users/:id/login-history`
Giriş geçmişi. **Admin only.**

**Response (200):**
```json
{
  "data": {
    "history": [
      { "logged_at": "2026-05-15T14:30:00Z", "success": true, "ip_address": "192.168.1.10", "user_agent": "Chrome" }
    ]
  }
}
```

---

## 4. 👤 Profile API (Tüm Roller)

### `GET /api/profile`
Kendi profil bilgilerini getir.

**Response (200):**
```json
{
  "data": {
    "user_id": 4, "username": "driver_ahmet", "full_name": "Ahmet Yılmaz",
    "email": "ahmet@belediye.gov.tr", "role": "driver", "driver_id": 1,
    "last_login_at": "2026-05-15T08:00:00Z"
  }
}
```

---

### `PUT /api/profile`
Kendi profil bilgilerini güncelle (ad, e-posta).

```json
{ "full_name": "Ahmet Yılmaz", "email": "ahmet_new@belediye.gov.tr" }
```

---

## 5. 🚛 Trucks API (Admin + Operator)

### `GET /api/trucks`
**Query Params:** `status`, `available`, `assignment_date`, `page`, `per_page`

- `available=true&assignment_date=YYYY-MM-DD` sadece secilen tarihte atanabilir, `idle` kamyonlari dondurur.
- Response icinde `is_available_for_assignment`, `availability_status`, `current_assignment_id` alanlari bulunur.

### `GET /api/trucks/:id`

### `POST /api/trucks`
```json
{ "plate": "34 DEF 456", "model": "MAN TGS", "capacity": 15000, "status": "idle" }
```

### `PUT /api/trucks/:id`
```json
{ "status": "maintenance" }
```

### `DELETE /api/trucks/:id`
**Admin only.**

---

## 6. 👨‍✈️ Drivers API (Admin + Operator)

### `GET /api/drivers`
**Query Params:** `active`, `available`, `assignment_date`

- `available=true&assignment_date=YYYY-MM-DD` sadece secilen tarihte aktif atamasi olmayan ve DB `status=available` olan aktif soforleri dondurur.
- Response icinde `status`, `is_available_for_assignment`, `availability_status`, `current_assignment_id` alanlari bulunur.
- `status` degerleri: `available`, `busy`, `inactive`. `busy`, seferdeki soforun kalici operasyonel durumudur.

### `POST /api/drivers`
```json
{ "name": "Yeni Şoför", "phone": "+90 532 999 0000", "license_type": "CE" }
```

### `PUT /api/drivers/:id`
### `DELETE /api/drivers/:id` — **Admin only** (soft delete)

---

## 7. 🗺️ Routes API

### `GET /api/routes`
**Erişim:** Admin, Operator, Driver (kendi rotası)

### `POST /api/routes/generate`
**Erişim:** Admin, Operator

```json
{
  "route_name": "Üsküdar-Şişli Hattı",
  "district": "Üsküdar",
  "start": [41.0261, 29.0155],
  "end": [41.0602, 28.9873]
}
```

### `DELETE /api/routes/:id` — **Admin only**

---

## 8. 📋 Assignments API

### `GET /api/assignments`
**Erişim:** Admin, Operator → Tümü | Driver → Sadece kendi

**Query Params:** `date`, `status`, `truck_id`, `driver_id`

**Driver için Response:** Sadece `driver_id = request.user.driver_id` filtreli

### `POST /api/assignments`
**Erişim:** Admin, Operator

```json
{ "truck_id": 1, "driver_id": 1, "route_id": 1, "assignment_date": "2026-05-15" }
```

**İş Kuralları:**
- Aynı kamyon aynı güne iki kez atanamaz
- Kamyon `idle` olmalı ve seçilen tarihte aktif ataması olmamalı
- Şoför aktif olmalı
- Şoförün seçilen tarihte `pending` veya `in_progress` ataması olmamalı
- Başarılı atama `in_progress` oluşturulur ve kamyon `active` yapılır

### `PUT /api/assignments/:id/status`
**Erişim:** Admin, Operator → Tüm durumlar | Driver → Sadece `in_progress` / `completed`

```json
{ "status": "in_progress" }
```

---

## 9. 📍 GPS API

### `GET /api/trucks/location`
**Erişim:** Admin, Operator, Viewer

### `GET /api/trucks/:id/location`
### `GET /api/trucks/:id/location/history`
### `POST /api/trucks/location/update` — **Admin only (sistem)**

---

## 10. ♻️ Collections API

### `POST /api/collections`
**Erişim:** Admin, Operator → Tüm atamalar | Driver → Sadece kendi ataması

```json
{ "assignment_id": 1, "collected_weight": 1250.5 }
```

**Driver kısıtı:** `assignment.driver_id == request.user.driver_id` kontrolü yapılır.

---

## 11. 📊 Dashboard & Analytics API

### `GET /api/dashboard/stats`
**Erişim:** Admin, Operator, Viewer

### `GET /api/dashboard/collections/daily`
**Query Params:** `days` (default: 30)

### `GET /api/dashboard/districts`

---

## 12. 📈 Reports API

### `GET /api/reports/summary`
**Erişim:** Admin, Operator, Viewer

**Query Params:**

| Parametre | Açıklama | Örnek |
|-----------|----------|-------|
| `from` | Başlangıç tarihi | `2026-05-01` |
| `to` | Bitiş tarihi | `2026-05-15` |

**Response:**
```json
{
  "data": {
    "period": { "from": "2026-05-01", "to": "2026-05-15" },
    "total_kg": 215840.5,
    "total_assignments": 210,
    "completed_assignments": 195,
    "cancelled_assignments": 15,
    "active_trucks_avg": 11.2,
    "top_districts": [...],
    "top_drivers": [...],
    "top_trucks": [...]
  }
}
```

### `GET /api/reports/export`
Excel/PDF export.

**Query Params:** `format` (`excel` / `pdf`), `from`, `to`

---

## 13. 🚛 Driver Panel API

### `GET /api/driver/today`
Şoförün bugünkü atamasını getirir. **Driver only.**

**Response:**
```json
{
  "data": {
    "assignment_id": 1,
    "route": { "route_name": "Kadıköy-Moda Sahil", "district": "Kadıköy", "estimated_distance": 5.2, "coordinates": [...] },
    "truck": { "plate": "34 ABC 101", "model": "Mercedes Econic", "capacity": 12000 },
    "status": "in_progress",
    "assignment_date": "2026-05-15",
    "collections_today": [ { "collected_weight": 1500.0, "collection_time": "..." } ]
  }
}
```

### `GET /api/driver/history`
Son 30 günlük geçmiş. **Driver only.**

**Query Params:** `days` (default: 7, max: 30)

---

## 14. Rate Limiting

| Endpoint | Limit | Kural |
|----------|-------|-------|
| `POST /api/auth/login` | **5/dakika** | IP bazlı |
| `POST /api/auth/refresh` | 20/dakika | User bazlı |
| `POST /api/routes/generate` | 10/dakika | User bazlı |
| `POST /api/trucks/location/update` | 60/dakika | — |
| Diğer GET | 100/dakika | IP bazlı |
| Diğer POST/PUT/DELETE | 30/dakika | User bazlı |
