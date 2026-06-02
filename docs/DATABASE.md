# 🧱 Veritabanı Tasarımı – DATABASE.md

## 1. Genel Bakış

Sistem **9 ana tablo** üzerine kuruludur. İlişkisel veritabanı modeli (Relational Model) kullanılarak veri bütünlüğü, tutarlılık ve verimli sorgulama sağlanır.

| Tablo | Açıklama | Kayıt Hacmi |
|-------|----------|-------------|
| `Users` | Sistem kullanıcıları (tüm roller) | Düşük (~10-100) |
| `RefreshTokens` | JWT refresh token kayıtları | Orta (~aktif oturum × kullanıcı) |
| `LoginHistory` | Giriş/çıkış audit logu | Yüksek (~günlük) |
| `Trucks` | Çöp kamyonları | Düşük (~50-200) |
| `Drivers` | Şoförler | Düşük (~100-300) |
| `Routes` | Toplama rotaları | Orta (~50-500) |
| `Assignments` | Atamalar (core) | Yüksek (~günlük) |
| `TruckLocations` | GPS konum logları | Çok yüksek (~saniyede) |
| `Collections` | Çöp toplama verileri | Yüksek (~günlük) |

---

## 2. ER Diyagramı

```
┌──────────────────┐     1:N    ┌─────────────────┐
│     Users        │──────────►│  RefreshTokens  │
├──────────────────┤            └─────────────────┘
│ PK user_id       │     1:N    ┌─────────────────┐
│    username      │──────────►│  LoginHistory   │
│    password_hash │            └─────────────────┘
│    role          │
│    driver_id(FK) │────────────────────────────────┐
└──────────────────┘                                │
         │ created_by / recorded_by                 │
         ▼                                          ▼
┌──────────────┐         ┌──────────────────┐  ┌──────────────┐
│   Drivers    │         │   Assignments    │  │    Trucks    │
├──────────────┤         ├──────────────────┤  ├──────────────┤
│ PK driver_id │───1:N──►│ PK assignment_id │◄─│ PK truck_id  │
│    name      │         │ FK truck_id      │  │    plate     │
│    phone     │         │ FK driver_id     │  │    model     │
│    license   │         │ FK route_id      │  │    capacity  │
└──────────────┘         │ FK created_by    │  │    status    │
                         └────────┬─────────┘  └──────┬───────┘
                                  │                   │
                              1:N │               1:N │
                                  ▼                   ▼
                   ┌──────────────────┐   ┌───────────────────┐
                   │  Collections     │   │  TruckLocations   │
                   ├──────────────────┤   ├───────────────────┤
                   │ PK collection_id │   │ PK location_id    │
                   │ FK assignment_id │   │ FK truck_id       │
                   │ FK recorded_by   │   │    latitude       │
                   │    weight        │   │    longitude      │
                   │    coll_time     │   │    speed          │
                   └──────────────────┘   └───────────────────┘

                   ┌──────────────────┐
                   │    Routes        │
                   ├──────────────────┤
                   │ PK route_id      │◄── Assignments.route_id
                   │    route_name    │
                   │    district      │
                   │    est_distance  │
                   │    coordinates   │
                   └──────────────────┘
```

---

## 3. Tablo Detayları

### 3.0 Users (Sistem Kullanıcıları) — YENİ

| Kolon | Tip | Constraint | Açıklama |
|-------|-----|------------|----------|
| `user_id` | INT | PK, AUTO_INCREMENT | Benzersiz kullanıcı ID |
| `username` | VARCHAR(50) | NOT NULL, UNIQUE | Giriş adı |
| `password_hash` | VARCHAR(255) | NOT NULL | pbkdf2/bcrypt hash |
| `full_name` | VARCHAR(100) | NOT NULL | Ad soyad |
| `email` | VARCHAR(150) | UNIQUE | E-posta |
| `role` | ENUM | NOT NULL | admin/operator/driver/viewer |
| `driver_id` | INT | FK → Drivers, NULL | Sadece driver rolü |
| `is_active` | BOOLEAN | DEFAULT TRUE | Hesap aktifliği |
| `failed_login_attempts` | TINYINT | DEFAULT 0 | Başarısız giriş sayacı |
| `locked_until` | DATETIME | NULL | Kilit bitiş zamanı |
| `last_login_at` | DATETIME | NULL | Son giriş zamanı |
| `last_login_ip` | VARCHAR(45) | NULL | Son giriş IP |
| `created_at` | TIMESTAMP | DEFAULT NOW() | Kayıt tarihi |

**İndeksler:** `PRIMARY KEY (user_id)`, `UNIQUE (username)`, `UNIQUE (email)`, `INDEX (role)`, `INDEX (is_active)`

---

### 3.0b RefreshTokens — YENİ

| Kolon | Tip | Constraint | Açıklama |
|-------|-----|------------|----------|
| `token_id` | INT | PK, AUTO_INCREMENT | Token ID |
| `user_id` | INT | FK → Users, NOT NULL | Kullanıcı |
| `token_hash` | VARCHAR(255) | NOT NULL, UNIQUE | Hash değeri |
| `expires_at` | DATETIME | NOT NULL | Geçerlilik süresi |
| `revoked` | BOOLEAN | DEFAULT FALSE | İptal durumu |
| `ip_address` | VARCHAR(45) | NULL | Oluşturulduğu IP |
| `created_at` | TIMESTAMP | DEFAULT NOW() | Oluşturma zamanı |

---

### 3.0c LoginHistory — YENİ

| Kolon | Tip | Constraint | Açıklama |
|-------|-----|------------|----------|
| `log_id` | INT | PK, AUTO_INCREMENT | Log ID |
| `user_id` | INT | FK → Users, NULL | Kullanıcı (NULL=bilinmeyen) |
| `username_attempt` | VARCHAR(50) | NOT NULL | Girilen kullanıcı adı |
| `success` | BOOLEAN | NOT NULL | Başarı durumu |
| `ip_address` | VARCHAR(45) | NULL | IP adresi |
| `failure_reason` | VARCHAR(100) | NULL | Başarısızlık nedeni |
| `logged_at` | TIMESTAMP | DEFAULT NOW() | Kayıt zamanı |

---

### 3.1 Trucks (Kamyonlar)

| Kolon | Tip | Constraint | Açıklama |
|-------|-----|------------|----------|
| `truck_id` | INT | PK, AUTO_INCREMENT | Benzersiz kamyon ID |
| `plate` | VARCHAR(20) | NOT NULL, UNIQUE | Plaka numarası |
| `model` | VARCHAR(50) | NOT NULL | Araç modeli |
| `capacity` | INT | NOT NULL, CHECK > 0 | Kapasite (kg) |
| `status` | ENUM | NOT NULL, DEFAULT 'idle' | Durum |
| `created_at` | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | Kayıt tarihi |
| `updated_at` | TIMESTAMP | ON UPDATE CURRENT_TIMESTAMP | Güncelleme tarihi |

**Status Değerleri:**
- `active` – Aktif, görevde
- `maintenance` – Bakımda
- `broken` – Arızalı
- `idle` – Boşta

**İndeksler:**
- `PRIMARY KEY (truck_id)`
- `UNIQUE INDEX idx_plate (plate)`
- `INDEX idx_status (status)`

---

### 3.2 Drivers (Şoförler)

| Kolon | Tip | Constraint | Açıklama |
|-------|-----|------------|----------|
| `driver_id` | INT | PK, AUTO_INCREMENT | Benzersiz şoför ID |
| `name` | VARCHAR(100) | NOT NULL | Ad soyad |
| `phone` | VARCHAR(20) | NOT NULL, UNIQUE | Telefon |
| `license_type` | VARCHAR(10) | NOT NULL | Ehliyet sınıfı |
| `is_active` | BOOLEAN | DEFAULT TRUE | Aktiflik durumu |
| `status` | ENUM | DEFAULT 'available' | Operasyonel durum: available/busy/inactive |
| `created_at` | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | Kayıt tarihi |
| `updated_at` | TIMESTAMP | ON UPDATE CURRENT_TIMESTAMP | Son durum guncellemesi |

**Ehliyet Tipleri:** `B`, `C`, `CE`, `D`

**İndeksler:**
- `PRIMARY KEY (driver_id)`
- `UNIQUE INDEX idx_phone (phone)`
- `INDEX idx_active (is_active)`
- `INDEX idx_driver_status (status)`

---

### 3.3 Routes (Rotalar)

| Kolon | Tip | Constraint | Açıklama |
|-------|-----|------------|----------|
| `route_id` | INT | PK, AUTO_INCREMENT | Benzersiz rota ID |
| `route_name` | VARCHAR(100) | NOT NULL | Rota adı |
| `district` | VARCHAR(100) | NOT NULL | İlçe |
| `estimated_distance` | FLOAT | CHECK >= 0 | Tahmini mesafe (km) |
| `start_lat` | DOUBLE | NOT NULL | Başlangıç enlemi |
| `start_lng` | DOUBLE | NOT NULL | Başlangıç boylamı |
| `end_lat` | DOUBLE | NOT NULL | Bitiş enlemi |
| `end_lng` | DOUBLE | NOT NULL | Bitiş boylamı |
| `coordinates` | JSON | — | Rota koordinat dizisi |
| `created_at` | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | Kayıt tarihi |

**İndeksler:**
- `PRIMARY KEY (route_id)`
- `INDEX idx_district (district)`

---

### 3.4 Assignments (Atamalar) — Core Table

| Kolon | Tip | Constraint | Açıklama |
|-------|-----|------------|----------|
| `assignment_id` | INT | PK, AUTO_INCREMENT | Benzersiz atama ID |
| `truck_id` | INT | FK → Trucks, NOT NULL | Atanan kamyon |
| `driver_id` | INT | FK → Drivers, NOT NULL | Atanan şoför |
| `route_id` | INT | FK → Routes, NOT NULL | Atanan rota |
| `assignment_date` | DATE | NOT NULL | Atama tarihi |
| `status` | ENUM | DEFAULT 'pending' | Atama durumu |
| `created_at` | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | Kayıt tarihi |

**Status Değerleri:** `pending`, `in_progress`, `completed`, `cancelled`

**Foreign Keys:**
```sql
FOREIGN KEY (truck_id) REFERENCES Trucks(truck_id) ON DELETE RESTRICT
FOREIGN KEY (driver_id) REFERENCES Drivers(driver_id) ON DELETE RESTRICT
FOREIGN KEY (route_id) REFERENCES Routes(route_id) ON DELETE RESTRICT
```

**İndeksler:**
- `PRIMARY KEY (assignment_id)`
- `INDEX idx_truck (truck_id)`
- `INDEX idx_driver (driver_id)`
- `INDEX idx_route (route_id)`
- `INDEX idx_date (assignment_date)`
- `UNIQUE INDEX idx_truck_date (truck_id, assignment_date)`

---

### 3.5 TruckLocations (GPS Logları)

| Kolon | Tip | Constraint | Açıklama |
|-------|-----|------------|----------|
| `location_id` | INT | PK, AUTO_INCREMENT | Benzersiz log ID |
| `truck_id` | INT | FK → Trucks, NOT NULL | Kamyon referansı |
| `latitude` | DOUBLE | NOT NULL | Enlem |
| `longitude` | DOUBLE | NOT NULL | Boylam |
| `speed` | FLOAT | DEFAULT 0 | Hız (km/h) |
| `timestamp` | DATETIME | NOT NULL, DEFAULT NOW() | Kayıt zamanı |

**Foreign Keys:**
```sql
FOREIGN KEY (truck_id) REFERENCES Trucks(truck_id) ON DELETE CASCADE
```

**İndeksler:**
- `PRIMARY KEY (location_id)`
- `INDEX idx_truck_time (truck_id, timestamp DESC)`
- `INDEX idx_timestamp (timestamp)`

> ⚠️ **Performans Notu:** Bu tablo çok hızlı büyür. 30 günden eski kayıtlar düzenli olarak arşivlenmeli veya partition uygulanmalıdır.

---

### 3.6 Collections (Çöp Toplama Verileri)

| Kolon | Tip | Constraint | Açıklama |
|-------|-----|------------|----------|
| `collection_id` | INT | PK, AUTO_INCREMENT | Benzersiz toplama ID |
| `assignment_id` | INT | FK → Assignments, NOT NULL | Atama referansı |
| `collected_weight` | FLOAT | NOT NULL, CHECK > 0 | Toplanan ağırlık (kg) |
| `collection_time` | DATETIME | NOT NULL, DEFAULT NOW() | Toplama zamanı |

**Foreign Keys:**
```sql
FOREIGN KEY (assignment_id) REFERENCES Assignments(assignment_id) ON DELETE CASCADE
```

**İndeksler:**
- `PRIMARY KEY (collection_id)`
- `INDEX idx_assignment (assignment_id)`
- `INDEX idx_time (collection_time)`

---

## 4. İlişki Özeti

| İlişki | Tür | Açıklama |
|--------|-----|----------|
| **Users → Drivers** | 1:1 | driver rolündeki kullanıcı bir şoförle eşleşir |
| **Users → RefreshTokens** | 1:N | Bir kullanıcının birden çok aktif refresh token'ı olabilir |
| **Users → LoginHistory** | 1:N | Bir kullanıcının giriş log geçmişi |
| **Users → Assignments** | 1:N | Operatör/admin atama oluşturabilir (created_by) |
| **Users → Collections** | 1:N | Driver/operator toplama kaydeder (recorded_by) |
| Drivers → Assignments | 1:N | Bir şoför birden çok atamaya sahip olabilir |
| Trucks → Assignments | 1:N | Bir kamyon birden çok atamaya sahip olabilir |
| Routes → Assignments | 1:N | Bir rota birden çok atamaya sahip olabilir |
| Assignments → Collections | 1:N | Bir atamada birden çok çöp toplama yapılabilir |
| Trucks → TruckLocations | 1:N | Bir kamyonun birden çok konum kaydı olabilir |

---

## 5. Örnek Sorgular

### Aktif kamyonların son konumları
```sql
SELECT t.plate, t.status, tl.latitude, tl.longitude, tl.timestamp
FROM Trucks t
JOIN TruckLocations tl ON t.truck_id = tl.truck_id
WHERE tl.timestamp = (
    SELECT MAX(timestamp) FROM TruckLocations
    WHERE truck_id = t.truck_id
)
AND t.status = 'active';
```

### Günlük toplam çöp miktarı
```sql
SELECT DATE(c.collection_time) AS tarih,
       SUM(c.collected_weight) AS toplam_kg
FROM Collections c
GROUP BY DATE(c.collection_time)
ORDER BY tarih DESC
LIMIT 30;
```

### Şoför performans raporu
```sql
SELECT d.name,
       COUNT(a.assignment_id) AS toplam_gorev,
       SUM(c.collected_weight) AS toplam_cop_kg
FROM Drivers d
JOIN Assignments a ON d.driver_id = a.driver_id
JOIN Collections c ON a.assignment_id = c.assignment_id
WHERE a.assignment_date >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)
GROUP BY d.driver_id
ORDER BY toplam_cop_kg DESC;
```

### İlçe bazlı toplama istatistikleri
```sql
SELECT r.district,
       COUNT(DISTINCT a.assignment_id) AS gorev_sayisi,
       SUM(c.collected_weight) AS toplam_cop_kg,
       AVG(c.collected_weight) AS ortalama_cop_kg
FROM Routes r
JOIN Assignments a ON r.route_id = a.route_id
JOIN Collections c ON a.assignment_id = c.assignment_id
GROUP BY r.district
ORDER BY toplam_cop_kg DESC;
```

---

## 6. Veri Bütünlüğü Kuralları

1. **Referential Integrity**: Tüm foreign key'ler `ON DELETE RESTRICT` veya `ON DELETE CASCADE` ile korunur
2. **Unique Constraints**: Plaka ve telefon alanları benzersizdir
3. **Check Constraints**: Kapasite > 0, ağırlık > 0
4. **Default Values**: Status alanları varsayılan değerlere sahiptir
5. **NOT NULL**: Kritik alanlar boş bırakılamaz
6. **Timestamp**: Tüm tablolarda `created_at` otomatik kaydedilir

---

## 7. Partitioning Stratejisi (TruckLocations)

```sql
ALTER TABLE TruckLocations
PARTITION BY RANGE (YEAR(timestamp) * 100 + MONTH(timestamp)) (
    PARTITION p202601 VALUES LESS THAN (202602),
    PARTITION p202602 VALUES LESS THAN (202603),
    PARTITION p202603 VALUES LESS THAN (202604),
    PARTITION p_future VALUES LESS THAN MAXVALUE
);
```

> Aylık partition ile eski verilerin arşivlenmesi ve sorgu performansı optimize edilir.
