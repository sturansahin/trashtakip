-- ============================================================
-- Akıllı Belediye – Çöp Kamyonu Takip Sistemi
-- Veritabanı Şeması v2 (MySQL 8.0)
-- Kullanıcı Yönetimi & Auth tabloları eklendi
-- ============================================================

CREATE DATABASE IF NOT EXISTS akilli_belediye
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE akilli_belediye;

-- ============================================================
-- 1. USERS (Sistem Kullanıcıları)
-- ============================================================
CREATE TABLE Users (
    user_id INT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(50) NOT NULL UNIQUE COMMENT 'Giriş kullanıcı adı',
    password_hash VARCHAR(255) NOT NULL COMMENT 'bcrypt/pbkdf2 hash',
    full_name VARCHAR(100) NOT NULL COMMENT 'Ad soyad',
    email VARCHAR(150) UNIQUE COMMENT 'E-posta adresi',
    role ENUM('admin', 'operator', 'driver', 'viewer') NOT NULL DEFAULT 'viewer' COMMENT 'Kullanıcı rolü',
    driver_id INT DEFAULT NULL COMMENT 'Sadece driver rolü için – Drivers tablosuyla ilişki',
    is_active BOOLEAN NOT NULL DEFAULT TRUE COMMENT 'Hesap aktiflik durumu',
    failed_login_attempts TINYINT UNSIGNED NOT NULL DEFAULT 0 COMMENT 'Ardışık başarısız giriş sayısı',
    locked_until DATETIME DEFAULT NULL COMMENT 'Hesap kilit bitiş zamanı',
    last_login_at DATETIME DEFAULT NULL COMMENT 'Son başarılı giriş zamanı',
    last_login_ip VARCHAR(45) DEFAULT NULL COMMENT 'Son giriş IP adresi',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    INDEX idx_role (role),
    INDEX idx_active (is_active)
) ENGINE=InnoDB COMMENT='Sistem kullanıcıları tablosu';

-- ============================================================
-- 2. REFRESH TOKENS (JWT Refresh Token Yönetimi)
-- ============================================================
CREATE TABLE RefreshTokens (
    token_id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    token_hash VARCHAR(255) NOT NULL UNIQUE COMMENT 'Refresh token hash değeri',
    expires_at DATETIME NOT NULL COMMENT 'Token geçerlilik süresi',
    revoked BOOLEAN NOT NULL DEFAULT FALSE COMMENT 'Token iptal durumu',
    user_agent VARCHAR(255) DEFAULT NULL COMMENT 'Tarayıcı/istemci bilgisi',
    ip_address VARCHAR(45) DEFAULT NULL COMMENT 'Token oluşturulduğundaki IP',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id) REFERENCES Users(user_id) ON DELETE CASCADE ON UPDATE CASCADE,

    INDEX idx_user (user_id),
    INDEX idx_expires (expires_at)
) ENGINE=InnoDB COMMENT='JWT refresh token kayıtları';

-- ============================================================
-- 3. LOGIN HISTORY (Giriş Geçmişi / Audit)
-- ============================================================
CREATE TABLE LoginHistory (
    log_id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT DEFAULT NULL COMMENT 'NULL olabilir: bilinmeyen kullanıcı denemesi',
    username_attempt VARCHAR(50) NOT NULL COMMENT 'Girilen kullanıcı adı',
    success BOOLEAN NOT NULL COMMENT 'Giriş başarılı mı?',
    ip_address VARCHAR(45) DEFAULT NULL,
    user_agent VARCHAR(255) DEFAULT NULL,
    failure_reason VARCHAR(100) DEFAULT NULL COMMENT 'Başarısız ise neden',
    logged_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id) REFERENCES Users(user_id) ON DELETE SET NULL ON UPDATE CASCADE,

    INDEX idx_user (user_id),
    INDEX idx_logged_at (logged_at),
    INDEX idx_ip (ip_address)
) ENGINE=InnoDB COMMENT='Kullanıcı giriş geçmişi';

-- ============================================================
-- 4. TRUCKS (Kamyonlar)
-- ============================================================
CREATE TABLE Trucks (
    truck_id INT PRIMARY KEY AUTO_INCREMENT,
    plate VARCHAR(20) NOT NULL UNIQUE COMMENT 'Plaka numarası',
    model VARCHAR(50) NOT NULL COMMENT 'Araç modeli',
    capacity INT NOT NULL COMMENT 'Kapasite (kg)',
    status ENUM('active', 'idle', 'maintenance', 'broken') NOT NULL DEFAULT 'idle' COMMENT 'Araç durumu',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT chk_capacity CHECK (capacity > 0),
    INDEX idx_status (status)
) ENGINE=InnoDB COMMENT='Çöp kamyonları tablosu';

-- ============================================================
-- 5. DRIVERS (Şoförler)
-- ============================================================
CREATE TABLE Drivers (
    driver_id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL COMMENT 'Ad soyad',
    phone VARCHAR(20) NOT NULL UNIQUE COMMENT 'Telefon numarası',
    license_type VARCHAR(10) NOT NULL COMMENT 'Ehliyet sınıfı (B, C, CE, D)',
    is_active BOOLEAN NOT NULL DEFAULT TRUE COMMENT 'Aktiflik durumu',
    status ENUM('available', 'busy', 'inactive') NOT NULL DEFAULT 'available' COMMENT 'Operasyonel sofor durumu',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT chk_license CHECK (license_type IN ('B', 'C', 'CE', 'D')),
    INDEX idx_active (is_active),
    INDEX idx_driver_status (status)
) ENGINE=InnoDB COMMENT='Şoförler tablosu';

-- ============================================================
-- 6. ROUTES (Rotalar)
-- ============================================================
CREATE TABLE Routes (
    route_id INT PRIMARY KEY AUTO_INCREMENT,
    route_name VARCHAR(100) NOT NULL COMMENT 'Rota adı',
    district VARCHAR(100) NOT NULL COMMENT 'İlçe',
    estimated_distance FLOAT DEFAULT 0 COMMENT 'Tahmini mesafe (km)',
    start_lat DOUBLE NOT NULL COMMENT 'Başlangıç enlemi',
    start_lng DOUBLE NOT NULL COMMENT 'Başlangıç boylamı',
    end_lat DOUBLE NOT NULL COMMENT 'Bitiş enlemi',
    end_lng DOUBLE NOT NULL COMMENT 'Bitiş boylamı',
    coordinates JSON COMMENT 'Rota koordinat dizisi [[lat,lng], ...]',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT chk_distance CHECK (estimated_distance >= 0),
    INDEX idx_district (district)
) ENGINE=InnoDB COMMENT='Toplama rotaları tablosu';

-- ============================================================
-- 7. ASSIGNMENTS (Atamalar) – Core Table
-- ============================================================
CREATE TABLE Assignments (
    assignment_id INT PRIMARY KEY AUTO_INCREMENT,
    truck_id INT NOT NULL,
    driver_id INT NOT NULL,
    route_id INT NOT NULL,
    assignment_date DATE NOT NULL COMMENT 'Atama tarihi',
    status ENUM('pending', 'in_progress', 'completed', 'cancelled') NOT NULL DEFAULT 'pending' COMMENT 'Atama durumu',
    active_driver_date DATE GENERATED ALWAYS AS (
        CASE WHEN status IN ('pending', 'in_progress') THEN assignment_date ELSE NULL END
    ) STORED COMMENT 'Aktif atamalar icin sofor/tarih tekilligi',
    created_by INT DEFAULT NULL COMMENT 'Atamanın yapıldığı kullanıcı (admin/operator)',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (truck_id) REFERENCES Trucks(truck_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    FOREIGN KEY (driver_id) REFERENCES Drivers(driver_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    FOREIGN KEY (route_id) REFERENCES Routes(route_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    FOREIGN KEY (created_by) REFERENCES Users(user_id) ON DELETE SET NULL ON UPDATE CASCADE,

    INDEX idx_truck_date (truck_id, assignment_date),
    INDEX idx_driver_active_date (driver_id, active_driver_date),
    INDEX idx_driver (driver_id),
    INDEX idx_route (route_id),
    INDEX idx_date (assignment_date),
    INDEX idx_status (status)
) ENGINE=InnoDB COMMENT='Şoför-Kamyon-Rota atama tablosu (core)';

-- ============================================================
-- 8. TRUCK LOCATIONS (GPS Konum Logları)
-- ============================================================
CREATE TABLE TruckLocations (
    location_id INT PRIMARY KEY AUTO_INCREMENT,
    truck_id INT NOT NULL,
    latitude DOUBLE NOT NULL COMMENT 'Enlem',
    longitude DOUBLE NOT NULL COMMENT 'Boylam',
    speed FLOAT DEFAULT 0 COMMENT 'Hız (km/h)',
    timestamp DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT 'Kayıt zamanı',

    FOREIGN KEY (truck_id) REFERENCES Trucks(truck_id) ON DELETE CASCADE ON UPDATE CASCADE,

    INDEX idx_truck_time (truck_id, timestamp DESC),
    INDEX idx_timestamp (timestamp)
) ENGINE=InnoDB COMMENT='Kamyon GPS konum logları tablosu';

-- ============================================================
-- 9. COLLECTIONS (Çöp Toplama Verileri)
-- ============================================================
CREATE TABLE Collections (
    collection_id INT PRIMARY KEY AUTO_INCREMENT,
    assignment_id INT NOT NULL,
    collected_weight FLOAT NOT NULL COMMENT 'Toplanan ağırlık (kg)',
    collection_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT 'Toplama zamanı',
    recorded_by INT DEFAULT NULL COMMENT 'Kaydı giren kullanıcı (driver veya operator)',

    FOREIGN KEY (assignment_id) REFERENCES Assignments(assignment_id) ON DELETE CASCADE ON UPDATE CASCADE,
    FOREIGN KEY (recorded_by) REFERENCES Users(user_id) ON DELETE SET NULL ON UPDATE CASCADE,

    CONSTRAINT chk_weight CHECK (collected_weight > 0),

    INDEX idx_assignment (assignment_id),
    INDEX idx_time (collection_time)
) ENGINE=InnoDB COMMENT='Çöp toplama kayıtları tablosu';

-- ============================================================
-- FOREIGN KEY: Users.driver_id → Drivers
-- (Döngüsel bağımlılık için sonradan eklenir)
-- ============================================================
ALTER TABLE Users
    ADD CONSTRAINT fk_user_driver
    FOREIGN KEY (driver_id) REFERENCES Drivers(driver_id) ON DELETE SET NULL ON UPDATE CASCADE;

-- ============================================================
-- İLİŞKİ ÖZETİ:
-- Users ────────────────────────────────────────────────────┐
--   │ (role=driver → driver_id)                             │
--   └──────────────► Drivers ──1:N──► Assignments ──1:N──► Collections
--   │                                      │
--   │                              ┌───────┤
--   │                              │       └──► Routes
--   │                              └──► Trucks ──1:N──► TruckLocations
--   │
-- Users ──1:N──► RefreshTokens
-- Users ──1:N──► LoginHistory
-- Users ──1:N──► Assignments (created_by)
-- Users ──1:N──► Collections (recorded_by)
-- ============================================================
