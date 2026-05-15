# 🎨 Frontend Mimarisi – FRONTEND.md

## 1. Genel Bakış

Frontend, **Multi-Page Application (MPA)** mimarisiyle tasarlanmıştır. Her sayfa bağımsız HTML dosyasıdır ve ortak CSS/JS modüllerini paylaşır. Rol bazlı yönlendirme (`auth.js`) ile her kullanıcı tipi farklı panele erişir.

```
frontend/
├── login.html              → Giriş ekranı (tüm roller)
│
├── index.html              → Ana Dashboard (admin, operator, viewer)
├── map.html                → Harita & Canlı Takip (admin, operator, viewer)
├── management.html         → Yönetim Paneli (admin, operator)
├── reports.html            → Raporlar & Analizler (admin, operator, viewer)
├── users.html              → Kullanıcı Yönetimi (sadece admin)
├── profile.html            → Profil & Şifre Değiştirme (tüm roller)
│
├── driver-dashboard.html   → Şoför Paneli (sadece driver)
│
├── css/
│   ├── style.css           → Genel stiller & tema değişkenleri
│   ├── login.css           → Login sayfası özel stilleri
│   └── driver.css          → Şoför paneli özel stilleri
│
└── js/
    ├── auth.js             → Kimlik doğrulama & yönlendirme
    ├── api.js              → API iletişim katmanı
    ├── dashboard.js        → Dashboard mantığı
    ├── map.js              → Harita & GPS animasyon
    ├── management.js       → CRUD form işlemleri
    ├── reports.js          → Rapor ve grafik işlemleri
    ├── users.js            → Kullanıcı yönetimi
    ├── driver.js           → Şoför paneli işlemleri
    └── profile.js          → Profil yönetimi
```

---

## 2. Teknoloji Yığını

| Teknoloji | Versiyon | Kullanım |
|-----------|----------|----------|
| HTML5 | — | Sayfa yapısı, semantic markup |
| CSS3 | — | Özel stiller, CSS Variables |
| Bootstrap | 5.3 | Grid, components, utilities |
| Leaflet.js | 1.9 | Harita görselleştirme |
| Chart.js | 4.x | Dashboard ve rapor grafikleri |
| Vanilla JS | ES6+ | Uygulama mantığı |
| Fetch API | — | Backend iletişimi |

---

## 3. Sayfa Yapıları

### 3.1 🔐 Login Sayfası (`login.html`)

**Erişim:** Herkese açık (giriş yapılmamış kullanıcılar)
**Yönlendirme:** Başarılı girişte rol bazlı yönlendirme

```
┌─────────────────────────────────────┐
│          🏛️ Akıllı Belediye         │
│     Çöp Kamyonu Takip Sistemi       │
├─────────────────────────────────────┤
│                                     │
│   ┌─────────────────────────────┐   │
│   │  🔒 Sisteme Giriş           │   │
│   │                             │   │
│   │  [Kullanıcı Adı          ]  │   │
│   │  [Şifre               🔑 ]  │   │
│   │                             │   │
│   │  ☐ Beni Hatırla             │   │
│   │                             │   │
│   │       [ GİRİŞ YAP ]         │   │
│   │                             │   │
│   │  Şifremi unuttum            │   │
│   └─────────────────────────────┘   │
│                                     │
│  © 2026 Akıllı Belediye Sistemi    │
└─────────────────────────────────────┘
```

**Özellikler:**
- Rol bazlı otomatik yönlendirme (driver → driver-dashboard, diğerleri → index)
- JWT token localStorage'a kaydedilir
- "Beni Hatırla" (refresh token ile 7 gün)
- Şifre göster/gizle toggle
- Hatalı giriş sayacı (5 deneme → 15dk kilit)
- "Şifremi Unuttum" linki

---

### 3.2 📊 Ana Dashboard (`index.html`)

**Erişim:** admin, operator, viewer
**Amaç:** Operasyonel metriklerin görselleştirilmesi

```
┌────────────────────────────────────────────────────────┐
│  🏛️ Akıllı Belediye   Dashboard │ Harita │ Yönetim ...  │ 👤 Ahmet ▾ │
├────────────────────────────────────────────────────────┤
│  Hoşgeldiniz, Ahmet Bey │ 15 Mayıs 2026, Çarşamba      │
├──────────┬──────────┬──────────┬──────────────────────┤
│ 🚛 Aktif │ ♻️ Çöp   │ 📋 Görev │ 🔴 Arıza             │
│   12/45  │ 15.4 ton │  18 gün  │    5 araç             │
│  ▲ +2    │ ▲ %8.3   │ 14 tamam │  ▼ -1                │
├──────────┴──────────┴──────────┴──────────────────────┤
│  ┌────────────────────────┐ ┌─────────────────────┐    │
│  │ 📈 Son 30 Gün Çöp      │ │ 🏙️ İlçe Dağılımı   │    │
│  │   Toplama Trendi       │ │   (Bar Chart)       │    │
│  │   (Line Chart)         │ │                     │    │
│  └────────────────────────┘ └─────────────────────┘    │
├────────────────────────────────────────────────────────┤
│  ┌───────────────────────────────────────────────────┐  │
│  │  📋 Bugünkü Atamalar (Canlı Durum)                │  │
│  │  Şoför        │ Kamyon      │ Rota      │ Durum   │  │
│  │  Ahmet Yılmaz │ 34 ABC 101  │ Kadıköy   │ 🟢 Devam│  │
│  │  Mehmet Kaya  │ 34 ABC 102  │ Beşiktaş  │ 🟡 Bekl │  │
│  └───────────────────────────────────────────────────┘  │
└────────────────────────────────────────────────────────┘
```

**Metrik Kartları:**
- Aktif Araç Sayısı (yeşil, değişim oranıyla)
- Günlük Toplanan Çöp / ton (turuncu)
- Bugünkü Görev Sayısı / tamamlanan (mavi)
- Arızalı Araç Sayısı (kırmızı)

**Grafikler:**
- Line Chart: Son 30 gün toplama trendi
- Bar Chart: İlçe bazlı çöp dağılımı
- Doughnut Chart: Araç durum dağılımı

**Rol Bazlı Görünüm:**
- `viewer`: Düzenleme butonları gizli
- `operator`: Atama oluştur butonu görünür
- `admin`: Tüm aksiyonlar görünür

---

### 3.3 🗺️ Harita Sayfası (`map.html`)

**Erişim:** admin, operator, viewer

```
┌────────────────────────────────────────────────────────┐
│  NAVBAR                                                │
├──────────────┬─────────────────────────────────────────┤
│ 🚛 Araçlar  │                                         │
│              │                                         │
│ 34 ABC 101  │         LEAFLET MAP                     │
│ 🟢 Devam    │         (İstanbul – zoom 12)            │
│              │                                         │
│ 34 ABC 102  │    🚛  marker (aktif – yeşil)           │
│ 🟡 Bekliyor │         ──── rota çizgisi               │
│              │                                         │
│ 34 ABC 105  │    🚛  marker (bakım – sarı)            │
│ 🟠 Bakım    │                                         │
│              │    🔴  marker (arıza – kırmızı)        │
│ ──────────  │                                         │
│ 🔍 Ara...   │                                         │
├──────────────┴─────────────────────────────────────────┤
│ 🟢 Aktif: 12  🟡 Boşta: 28  🟠 Bakım: 3  🔴 Arıza: 2 │
└────────────────────────────────────────────────────────┘
```

**Özellikler:**
- Durum bazlı renkli marker ikonları
- Marker popup: Plaka, şoför adı, hız, son güncelleme
- Rota polyline çizimi (dashed)
- Sidebar araç listesi (arama + filtre)
- Auto-refresh: 2 saniyede bir
- Sidebar araç tıklama → haritada zoom
- Cluster: 50+ araç için marker clustering
- Tam ekran butonu

---

### 3.4 ⚙️ Yönetim Paneli (`management.html`)

**Erişim:** admin, operator

```
┌────────────────────────────────────────────────────────┐
│  NAVBAR                                                │
├────────────────────────────────────────────────────────┤
│  [🚛 Kamyonlar] [👨‍✈️ Şoförler] [🗺️ Rotalar] [📋 Atamalar] │
├────────────────────────────────────────────────────────┤
│  ┌──────────────────────────────────────────────────┐  │
│  │  ➕ Yeni Kamyon Ekle                              │  │
│  │  ┌────────────┐ ┌────────────┐ ┌──────────────┐  │  │
│  │  │ Plaka      │ │ Model      │ │ Kapasite (kg)│  │  │
│  │  └────────────┘ └────────────┘ └──────────────┘  │  │
│  │  ┌─────────────────┐                             │  │
│  │  │ Durum ▾         │    [İptal]  [💾 Kaydet]     │  │
│  │  └─────────────────┘                             │  │
│  └──────────────────────────────────────────────────┘  │
├────────────────────────────────────────────────────────┤
│  🔍 [Ara...]         Toplam: 45 araç                   │
│  ┌──┬────────────┬─────────────────┬──────┬──────────┐  │
│  │ID│ Plaka      │ Model           │ Kap. │ Durum    │  │
│  ├──┼────────────┼─────────────────┼──────┼──────────┤  │
│  │1 │ 34 ABC 101 │ Mercedes Econic │ 12t  │ 🟢 Aktif │  │
│  │  │            │                 │      │ ✏️ 🗑️    │  │
│  └──┴────────────┴─────────────────┴──────┴──────────┘  │
│  ◀ 1 2 3 ... ▶                                          │
└────────────────────────────────────────────────────────┘
```

**Tab İçerikleri:**

| Tab | Form Alanları | Tablo Kolonları | Admin Only |
|-----|---------------|-----------------|------------|
| 🚛 Kamyonlar | Plaka, Model, Kapasite, Durum | ID, Plaka, Model, Kap., Durum, İşlemler | Silme |
| 👨‍✈️ Şoförler | Ad, Telefon, Ehliyet, Aktif | ID, Ad, Telefon, Ehliyet, Durum, İşlemler | Silme |
| 🗺️ Rotalar | Ad, İlçe, Başl./Bitiş nokta | ID, Ad, İlçe, Mesafe, İşlemler | Silme |
| 📋 Atamalar | Kamyon▾, Şoför▾, Rota▾, Tarih | ID, Kamyon, Şoför, Rota, Tarih, Durum | İptal |

---

### 3.5 🚛 Şoför Paneli (`driver-dashboard.html`)

**Erişim:** Sadece driver rolü

```
┌─────────────────────────────────────────────────┐
│  🏛️ Akıllı Belediye  │  Merhaba, Ahmet Yılmaz 🚛 │
├─────────────────────────────────────────────────┤
│                                                 │
│  📅 BUGÜNKÜ GÖREV                               │
│  ┌───────────────────────────────────────────┐  │
│  │  Rota: Kadıköy-Moda Sahil                 │  │
│  │  Kamyon: 34 ABC 101 – Mercedes Econic     │  │
│  │  Mesafe: 5.2 km                           │  │
│  │  Atanma: 15 Mayıs 2026                    │  │
│  │  Durum: 🟡 Bekliyor                       │  │
│  │                                           │  │
│  │  [ ▶️ GÖREVE BAŞLA ]  [ ✅ GÖREVI BİTİR ]  │  │
│  └───────────────────────────────────────────┘  │
│                                                 │
│  ♻️ TOPLAMA KAYDI GİR                           │
│  ┌───────────────────────────────────────────┐  │
│  │  Toplanan Çöp Miktarı: [______] kg        │  │
│  │                    [ 💾 KAYDET ]           │  │
│  └───────────────────────────────────────────┘  │
│                                                 │
│  📊 GEÇMİŞ GÖREVLER (Son 7 Gün)                │
│  ┌───────────────────────────────────────────┐  │
│  │  Tarih       │ Rota        │ Kg  │ Durum  │  │
│  │  14 Mayıs    │ Kadıköy     │ 3.2t│ ✅     │  │
│  │  13 Mayıs    │ Beşiktaş    │ 2.8t│ ✅     │  │
│  └───────────────────────────────────────────┘  │
│                                                 │
│  📞 ACİL İLETİŞİM: 0212 XXX XX XX              │
└─────────────────────────────────────────────────┘
```

**Özellikler:**
- Sadece bugünkü atama gösterilir
- Görev başla / bitir butonları (assignment status günceller)
- Toplama verisi kg girişi
- Son 7 gün geçmiş görev tablosu
- Acil iletişim bilgisi
- Çıkış butonu

---

### 3.6 📈 Raporlar (`reports.html`)

**Erişim:** admin, operator, viewer

```
┌────────────────────────────────────────────────────────┐
│  NAVBAR                                                │
├────────────────────────────────────────────────────────┤
│  📅 [Başlangıç Tarihi] → [Bitiş Tarihi]  [🔍 Filtrele] │
├────────────────────────────────────────────────────────┤
│  ┌───────────────────────┐ ┌───────────────────────┐   │
│  │ 📊 Günlük Çöp Toplama │ │ 🏙️ İlçe Bazlı Özet   │   │
│  │   (Line / Bar toggle) │ │   (Horizontal Bar)    │   │
│  └───────────────────────┘ └───────────────────────┘   │
├────────────────────────────────────────────────────────┤
│  ┌───────────────────────┐ ┌───────────────────────┐   │
│  │ 🚛 Araç Performansı   │ │ 👨‍✈️ Şoför Performansı  │   │
│  │   (Top 10 tablo)      │ │   (Top 10 tablo)      │   │
│  └───────────────────────┘ └───────────────────────┘   │
├────────────────────────────────────────────────────────┤
│  [ ⬇️ Excel İndir ]  [ ⬇️ PDF İndir ]                  │
└────────────────────────────────────────────────────────┘
```

**Rapor İçerikleri:**

| Rapor | Açıklama | Grafik Tipi |
|-------|----------|-------------|
| Günlük Çöp Trendi | Seçili dönemdeki günlük toplam (kg) | Line Chart |
| İlçe Dağılımı | İlçe bazlı toplam çöp | Horizontal Bar |
| Araç Performansı | En çok çöp toplayan araçlar | Table + Badge |
| Şoför Performansı | En çok görev tamamlayan şoförler | Table + Badge |
| Görev Tamamlanma | Tamamlanan vs iptal edilen görev oranı | Doughnut |

---

### 3.7 👥 Kullanıcı Yönetimi (`users.html`)

**Erişim:** Sadece admin

```
┌────────────────────────────────────────────────────────┐
│  NAVBAR                                                │
├────────────────────────────────────────────────────────┤
│  ➕ Yeni Kullanıcı Ekle                                │
│  ┌──────────────┐ ┌──────────┐ ┌───────────────────┐   │
│  │ Ad Soyad     │ │ Username │ │ Rol ▾             │   │
│  └──────────────┘ └──────────┘ └───────────────────┘   │
│  ┌──────────────┐  (driver ise şoför seç ▾)            │
│  │ Şifre        │  [İptal]  [💾 Kaydet]                │
│  └──────────────┘                                      │
├────────────────────────────────────────────────────────┤
│  🔍 [Ara...]    Rol: [Tümü ▾]    Toplam: 28 kullanıcı  │
│  ┌──┬────────┬────────────┬────────┬──────┬─────────┐  │
│  │ID│ Ad     │ Username   │ Rol    │Durum │ İşlemler│  │
│  ├──┼────────┼────────────┼────────┼──────┼─────────┤  │
│  │1 │ Admin  │ admin      │ 👑Admin│ 🟢   │ ✏️ 🔑 🗑│  │
│  │2 │ Ahmet  │ ahmetyilmaz│ 🚛Driv.│ 🟢   │ ✏️ 🔑 🗑│  │
│  └──┴────────┴────────────┴────────┴──────┴─────────┘  │
└────────────────────────────────────────────────────────┘
```

**Özellikler:**
- Kullanıcı ekleme (rol seçimi, driver ise Drivers tablosundaki kayıtla eşleştirme)
- Şifre sıfırlama (🔑 butonu → modal)
- Kullanıcı aktif/pasif yapma
- Kullanıcı silme (admin kendini silemez)
- Rol bazlı filtreleme

---

### 3.8 👤 Profil Sayfası (`profile.html`)

**Erişim:** Tüm roller

```
┌─────────────────────────────────────────┐
│  NAVBAR                                 │
├─────────────────────────────────────────┤
│  ┌───────────────────────────────────┐  │
│  │  👤  [Avatar]  Ahmet Yılmaz      │  │
│  │       🚛 Şoför                    │  │
│  └───────────────────────────────────┘  │
│                                         │
│  📝 BİLGİLERİM                         │
│  ┌───────────────────────────────────┐  │
│  │ Ad Soyad: [Ahmet Yılmaz        ]  │  │
│  │ E-posta:  [ahmet@belediye.gov.tr] │  │
│  │ Telefon:  [+90 532 111 0001     ] │  │
│  │            [ 💾 Güncelle ]        │  │
│  └───────────────────────────────────┘  │
│                                         │
│  🔑 ŞİFRE DEĞİŞTİR                     │
│  ┌───────────────────────────────────┐  │
│  │ Mevcut Şifre: [               ]   │  │
│  │ Yeni Şifre:   [               ]   │  │
│  │ Tekrar:        [               ]   │  │
│  │                [ 🔑 Değiştir ]    │  │
│  └───────────────────────────────────┘  │
│                                         │
│  📋 SON GİRİŞ GEÇMİŞİ                  │
│  15 May 2026 14:30 – Chrome / Windows  │
│  14 May 2026 08:15 – Chrome / Windows  │
└─────────────────────────────────────────┘
```

---

## 4. JavaScript Modülleri

### 4.1 `auth.js` – Kimlik Doğrulama (YENİ)

**En kritik modül.** Tüm sayfalarda yüklenir.

```javascript
const Auth = {
    // Token işlemleri
    setTokens(access, refresh) {
        localStorage.setItem('access_token', access);
        localStorage.setItem('refresh_token', refresh);
    },
    getToken() { return localStorage.getItem('access_token'); },
    getRole() { /* JWT payload'dan decode */ },

    // Giriş kontrolü – her sayfa başında çağrılır
    requireAuth(allowedRoles = []) {
        if (!this.getToken()) { window.location.href = '/login.html'; return; }
        if (allowedRoles.length > 0 && !allowedRoles.includes(this.getRole())) {
            window.location.href = '/403.html';
        }
    },

    // Token yenileme
    async refreshToken() { ... },

    // Çıkış
    logout() {
        localStorage.clear();
        window.location.href = '/login.html';
    }
};
```

### 4.2 `api.js` – API İletişim Katmanı

```javascript
const API_BASE = 'http://localhost:5000/api';

const api = {
    async request(method, endpoint, data = null) {
        const headers = {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${Auth.getToken()}`
        };
        const res = await fetch(`${API_BASE}${endpoint}`, { method, headers, body: data ? JSON.stringify(data) : null });
        if (res.status === 401) { await Auth.refreshToken(); /* retry */ }
        if (!res.ok) throw await res.json();
        return res.json();
    },
    get: (ep) => api.request('GET', ep),
    post: (ep, d) => api.request('POST', ep, d),
    put: (ep, d) => api.request('PUT', ep, d),
    delete: (ep) => api.request('DELETE', ep)
};
```

### 4.3 Diğer Modüller

| Modül | Sorumluluk |
|-------|------------|
| `dashboard.js` | Metrik kartları, Chart.js, atamalar tablosu, auto-refresh |
| `map.js` | Leaflet başlatma, marker yönetimi, GPS animasyon, sidebar |
| `management.js` | Tab yönetimi, form validasyon, CRUD, pagination |
| `reports.js` | Tarih filtresi, rapor grafikleri, Excel/PDF export |
| `users.js` | Kullanıcı CRUD, şifre sıfırlama modal |
| `driver.js` | Görev durumu güncelleme, toplama kaydı, geçmiş tablo |
| `profile.js` | Bilgi güncelleme, şifre değiştirme, giriş geçmişi |

---

## 5. CSS Tema Sistemi

### CSS Variables

```css
:root {
    --primary: #2563eb;      --primary-dark: #1d4ed8;
    --success: #16a34a;      --warning: #f59e0b;
    --danger: #dc2626;       --info: #0ea5e9;
    --bg-primary: #0f172a;   --bg-secondary: #1e293b;
    --bg-card: #1e293b;      --border: #334155;
    --text-primary: #f1f5f9; --text-secondary: #94a3b8;
    --radius-sm: 6px;        --radius-md: 10px;
    --radius-lg: 16px;       --transition: all 0.3s ease;
}
```

### Özel Bileşenler

| Bileşen | Açıklama |
|---------|----------|
| `.stat-card` | Glassmorphism metrik kartı |
| `.truck-marker` | Durum bazlı renkli harita marker |
| `.role-badge` | Rol rozeti (admin=mavi, operator=yeşil, driver=turuncu, viewer=gri) |
| `.status-badge` | Durum rozeti |
| `.sidebar` | Sliding panel |
| `.toast` | Sağ üst bildirim |
| `.skeleton` | Loading placeholder |

---

## 6. Responsive Tasarım

| Breakpoint | Dashboard / Yönetim | Harita | Şoför |
|------------|---------------------|--------|-------|
| `≥1200px` | Full layout | Sidebar açık | Kart layout |
| `992-1199px` | Sidebar daraltılmış | Sidebar dar | Kart layout |
| `768-991px` | Hamburger menü | Sidebar gizli | Kart layout |
| `<768px` | Tek kolon | Harita tam ekran | Tam ekran kart |

---

## 7. Navigasyon Yapısı

### Admin / Operator / Viewer Navbar
```
🏛️ Logo │ Dashboard │ Harita │ Yönetim │ Raporlar │ [Admin: Kullanıcılar] │ 👤 Ad ▾ (Profil / Çıkış)
```

### Driver Navbar
```
🏛️ Logo │ Görevlerim │ 👤 Ad ▾ (Profil / Çıkış)
```

### Login Sayfası
```
Header yok – tam ekran form
```

---

## 8. Performans Optimizasyonları

1. **`auth.js` önce yüklenir** – Sayfa içeriği render edilmeden yetki kontrolü
2. **Lazy loading** – Chart.js sadece dashboard/reports sayfasında yüklenir
3. **Debounced search** – Tablo aramalarında 300ms debounce
4. **Marker clustering** – 50+ kamyon için Leaflet.markercluster
5. **Pagination** – Büyük tablolarda sayfa bazlı yükleme
6. **SessionStorage cache** – API yanıtları kısa süre cache
