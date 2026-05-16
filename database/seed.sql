-- ============================================================
-- Akıllı Belediye – Örnek Veri v2 (Seed Data)
-- Kullanıcı hesapları eklendi
-- ============================================================

USE akilli_belediye;

-- ============================================================
-- DRIVERS – Önce şoförler (Users'dan önce gerekli)
-- ============================================================
INSERT INTO Drivers (name, phone, license_type, is_active) VALUES
('Ahmet Yılmaz',   '+90 532 111 0001', 'CE', TRUE),
('Mehmet Kaya',    '+90 533 222 0002', 'C',  TRUE),
('Ali Demir',      '+90 534 333 0003', 'CE', TRUE),
('Hasan Çelik',    '+90 535 444 0004', 'C',  TRUE),
('Hüseyin Şahin',  '+90 536 555 0005', 'CE', TRUE),
('İbrahim Arslan', '+90 537 666 0006', 'C',  TRUE),
('Mustafa Doğan',  '+90 538 777 0007', 'CE', TRUE),
('Osman Yıldız',   '+90 539 888 0008', 'C',  FALSE),
('Kemal Özdemir',  '+90 540 999 0009', 'CE', TRUE),
('Serkan Aydın',   '+90 541 000 0010', 'C',  TRUE);

-- ============================================================
-- USERS – Sistem Kullanıcıları
-- Şifreler: Werkzeug pbkdf2:sha256 ile hashlenmiş (GERÇEK)
-- Gerçek değerler: 'Admin@2026!' / 'Ops@2026!' / 'Driver@2026!' / 'View@2026!'
-- ⚠️ Production'da mutlaka değiştirilmeli!
-- ============================================================
INSERT INTO Users (username, password_hash, full_name, email, role, driver_id, is_active) VALUES

-- 👑 Admin (Admin@2026!)
('admin',
 'pbkdf2:sha256:1000000$NnD8JUMynFIava0e$a6e3358221fcf9879c5bd17e970e7dfc225fd6fc80f6a8db1dc26c860cd3e0e3',
 'Sistem Yöneticisi',
 'admin@belediye.gov.tr',
 'admin', NULL, TRUE),

-- 🧑‍💼 Operatörler (Ops@2026!)
('operator1',
 'pbkdf2:sha256:1000000$205pVFs19XAwSNTA$0d2ebd48ce8b5601ff399fa77c383574763eec5f4eb82cda27e69f7ba6614dd3',
 'Fatma Arslan',
 'fatma.arslan@belediye.gov.tr',
 'operator', NULL, TRUE),

('operator2',
 'pbkdf2:sha256:1000000$rkS4SV7euruwddgu$c5ee3a3339d20fceeab0cae3c6bf9ce9fe2448e39f8932812bb990ee034c4336',
 'Burak Kılıç',
 'burak.kilic@belediye.gov.tr',
 'operator', NULL, TRUE),

-- 🚛 Şoför Kullanıcıları (Driver@2026!)
('driver1',
 'pbkdf2:sha256:1000000$rOKh8d1YHpcwPJ5w$e38bef89ff55b64b5e20f3dda33fc5276671a55b97d37d842a791931154c9ae6',
 'Ahmet Yılmaz',
 'ahmet.yilmaz@belediye.gov.tr',
 'driver', 1, TRUE),

('driver2',
 'pbkdf2:sha256:1000000$V1B3m3nRRYM2IVxU$e9b9458f5c9b5254a791662ee609f9f452751110803352d8a3b46fc5e65edbcf',
 'Mehmet Kaya',
 'mehmet.kaya@belediye.gov.tr',
 'driver', 2, TRUE),

('driver3',
 'pbkdf2:sha256:1000000$UsIeMnKNDLOKTOLp$e43262353545f4f54d9641e5f8773cf9c593388def6c3f0be0f2bec41ecfd5be',
 'Ali Demir',
 'ali.demir@belediye.gov.tr',
 'driver', 3, TRUE),

('driver4',
 'pbkdf2:sha256:1000000$YLTyIX1FY02IRFZV$86e2b561fefa331750c7b374db54438567153a7f80a55fb6f72cecb8d0ff8efc',
 'Hasan Çelik',
 'hasan.celik@belediye.gov.tr',
 'driver', 4, TRUE),

('driver5',
 'pbkdf2:sha256:1000000$UVzQzC1cf6hKx7ss$a54e9a54323adead73435a29a1609fab1d60e90084d02607c46f32267c223634',
 'Hüseyin Şahin',
 'huseyin.sahin@belediye.gov.tr',
 'driver', 5, TRUE),

-- 👁️ İzleyici (View@2026!)
('viewer1',
 'pbkdf2:sha256:1000000$loiJiHcTUW7C4J84$cef5bed20cab346da91029bc30898f5c400d86a6412fc693e47a514027ad8ad3',
 'Kadir Yılmaz',
 'kadir.yilmaz@belediye.gov.tr',
 'viewer', NULL, TRUE),

('viewer2',
 'pbkdf2:sha256:1000000$4PLROfOmYWE4vgwk$060170f7161c3fac9e26caee9bae6f1aedc0365167670cd9c83eda22e345f228',
 'Selma Kara',
 'selma.kara@belediye.gov.tr',
 'viewer', NULL, TRUE);

-- ============================================================
-- TRUCKS – Örnek Kamyonlar
-- ============================================================
INSERT INTO Trucks (plate, model, capacity, status) VALUES
('34 ABC 101', 'Mercedes Econic 2630', 12000, 'active'),
('34 ABC 102', 'MAN TGS 33.400',       15000, 'active'),
('34 ABC 103', 'Volvo FE 320',         10000, 'idle'),
('34 ABC 104', 'Scania P320',          14000, 'active'),
('34 ABC 105', 'Renault D Wide',       11000, 'maintenance'),
('34 ABC 106', 'DAF CF 340',           13000, 'active'),
('34 ABC 107', 'Iveco Stralis',        12500, 'broken'),
('34 ABC 108', 'Mercedes Actros',      16000, 'idle'),
('34 ABC 109', 'MAN TGM 18.290',        9000, 'active'),
('34 ABC 110', 'Volvo FM 420',         18000, 'active');

-- ============================================================
-- ROUTES – Örnek Rotalar (İstanbul)
-- ============================================================
INSERT INTO Routes (route_name, district, estimated_distance, start_lat, start_lng, end_lat, end_lng, coordinates) VALUES
('Kadıköy-Moda Sahil', 'Kadıköy', 5.2,
 40.9923, 29.0295, 40.9860, 29.0250,
 '[[40.9923,29.0295],[40.9910,29.0280],[40.9900,29.0270],[40.9885,29.0260],[40.9860,29.0250]]'),

('Beşiktaş-Ortaköy', 'Beşiktaş', 3.8,
 41.0422, 29.0048, 41.0480, 29.0270,
 '[[41.0422,29.0048],[41.0440,29.0100],[41.0450,29.0150],[41.0465,29.0210],[41.0480,29.0270]]'),

('Üsküdar-Çengelköy', 'Üsküdar', 4.5,
 41.0261, 29.0155, 41.0400, 29.0500,
 '[[41.0261,29.0155],[41.0290,29.0200],[41.0320,29.0300],[41.0360,29.0400],[41.0400,29.0500]]'),

('Şişli-Mecidiyeköy', 'Şişli', 2.9,
 41.0602, 28.9873, 41.0670, 29.0100,
 '[[41.0602,28.9873],[41.0620,28.9920],[41.0640,28.9970],[41.0655,29.0030],[41.0670,29.0100]]'),

('Fatih-Eminönü', 'Fatih', 6.1,
 41.0186, 28.9398, 41.0170, 28.9700,
 '[[41.0186,28.9398],[41.0180,28.9450],[41.0175,28.9530],[41.0172,28.9620],[41.0170,28.9700]]'),

('Bakırköy-Ataköy', 'Bakırköy', 4.0,
 40.9800, 28.8720, 40.9900, 28.8400,
 '[[40.9800,28.8720],[40.9830,28.8650],[40.9850,28.8570],[40.9880,28.8480],[40.9900,28.8400]]');

-- ============================================================
-- ASSIGNMENTS – Operator (user_id=2) tarafından oluşturulmuş
-- ============================================================
INSERT INTO Assignments (truck_id, driver_id, route_id, assignment_date, status, created_by) VALUES
(1, 1, 1, CURDATE(),                             'in_progress', 2),
(2, 2, 2, CURDATE(),                             'in_progress', 2),
(4, 3, 3, CURDATE(),                             'in_progress', 2),
(6, 4, 4, CURDATE(),                             'pending',     2),
(9, 5, 5, CURDATE(),                             'in_progress', 2),
(10, 6, 6, CURDATE(),                            'pending',     2),
(1, 7, 2, DATE_SUB(CURDATE(), INTERVAL 1 DAY),   'completed',   2),
(2, 1, 3, DATE_SUB(CURDATE(), INTERVAL 1 DAY),   'completed',   2),
(4, 9, 1, DATE_SUB(CURDATE(), INTERVAL 1 DAY),   'completed',   1),
(6, 10, 5, DATE_SUB(CURDATE(), INTERVAL 2 DAY),  'completed',   2);

-- ============================================================
-- TRUCK LOCATIONS – Örnek GPS Logları
-- ============================================================
INSERT INTO TruckLocations (truck_id, latitude, longitude, speed, timestamp) VALUES
(1, 40.9923, 29.0295, 0,    DATE_SUB(NOW(), INTERVAL 10 MINUTE)),
(1, 40.9910, 29.0280, 25.5, DATE_SUB(NOW(), INTERVAL 8  MINUTE)),
(1, 40.9900, 29.0270, 30.0, DATE_SUB(NOW(), INTERVAL 6  MINUTE)),
(1, 40.9885, 29.0260, 28.0, DATE_SUB(NOW(), INTERVAL 4  MINUTE)),
(1, 40.9860, 29.0250, 22.0, DATE_SUB(NOW(), INTERVAL 2  MINUTE)),
(2, 41.0422, 29.0048, 0,    DATE_SUB(NOW(), INTERVAL 10 MINUTE)),
(2, 41.0440, 29.0100, 35.0, DATE_SUB(NOW(), INTERVAL 8  MINUTE)),
(2, 41.0450, 29.0150, 40.0, DATE_SUB(NOW(), INTERVAL 6  MINUTE)),
(4, 41.0261, 29.0155, 0,    DATE_SUB(NOW(), INTERVAL 8  MINUTE)),
(4, 41.0290, 29.0200, 20.0, DATE_SUB(NOW(), INTERVAL 6  MINUTE)),
(4, 41.0320, 29.0300, 33.0, DATE_SUB(NOW(), INTERVAL 4  MINUTE));

-- ============================================================
-- COLLECTIONS – recorded_by: driver kullanıcısı (user_id 4,5,6)
-- ============================================================
INSERT INTO Collections (assignment_id, collected_weight, collection_time, recorded_by) VALUES
(7,  3200.0, DATE_SUB(NOW(), INTERVAL 1 DAY),                       4),
(7,  2800.5, DATE_SUB(NOW(), INTERVAL 1 DAY) + INTERVAL 2 HOUR,     4),
(8,  4100.0, DATE_SUB(NOW(), INTERVAL 1 DAY),                       5),
(8,  3500.0, DATE_SUB(NOW(), INTERVAL 1 DAY) + INTERVAL 3 HOUR,     5),
(9,  2900.0, DATE_SUB(NOW(), INTERVAL 1 DAY),                       6),
(10, 3800.0, DATE_SUB(NOW(), INTERVAL 2 DAY),                       2),
(10, 2600.0, DATE_SUB(NOW(), INTERVAL 2 DAY) + INTERVAL 2 HOUR,     2),
(1,  1500.0, NOW() - INTERVAL 30 MINUTE,                            4),
(2,  2200.0, NOW() - INTERVAL 20 MINUTE,                            5),
(3,  1800.0, NOW() - INTERVAL 15 MINUTE,                            6);

-- ============================================================
-- LOGIN HISTORY – Örnek giriş kayıtları
-- ============================================================
INSERT INTO LoginHistory (user_id, username_attempt, success, ip_address, user_agent, logged_at) VALUES
(1, 'admin',         TRUE,  '192.168.1.10', 'Mozilla/5.0 Chrome/124', DATE_SUB(NOW(), INTERVAL 2  HOUR)),
(2, 'operator1',     TRUE,  '192.168.1.11', 'Mozilla/5.0 Chrome/124', DATE_SUB(NOW(), INTERVAL 4  HOUR)),
(4, 'driver_ahmet',  TRUE,  '192.168.1.20', 'Mozilla/5.0 Firefox/125',DATE_SUB(NOW(), INTERVAL 6  HOUR)),
(NULL, 'hacker',     FALSE, '203.0.113.55', 'curl/7.88',              DATE_SUB(NOW(), INTERVAL 1  HOUR));
