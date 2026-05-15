# 📍 GPS Simülasyon Sistemi – GPS_SIMULATION.md

## 1. Genel Bakış

Gerçek GPS donanımı yerine, **yazılımsal simülasyon** ile kamyon hareketleri oluşturulur. Sistem, önceden tanımlanmış rota koordinatları üzerinde zamanlı hareket sağlayarak gerçekçi bir canlı takip deneyimi sunar.

### Neden Simülasyon?

| Gerçek GPS | Simülasyon |
|------------|------------|
| Fiziksel cihaz gerektirir | Yazılımsal, cihaz gereksiz |
| Gerçek zamanlı veri | Kontrollü, öngörülebilir veri |
| Test edilmesi zor | Kolayca test edilebilir |
| Maliyet yüksek | Sıfır maliyet |
| Demo yapılamaz | Demo ve sunum için ideal |

---

## 2. Mimari

```
┌─────────────────────────────────────────────┐
│                  Frontend                    │
│                                              │
│  setInterval(2000ms)                         │
│       │                                      │
│       ▼                                      │
│  GET /api/trucks/location ──────────────┐    │
│       │                                 │    │
│       ▼                                 │    │
│  marker.setLatLng(newPos)               │    │
│  map.panTo(newPos) (opsiyonel)          │    │
└─────────────────────────────────┬───────┘    │
                                  │            │
┌─────────────────────────────────▼───────┐    │
│                Backend                   │    │
│                                          │    │
│  gps_service.py                          │    │
│       │                                  │    │
│       ├── get_route_coordinates(route_id)│    │
│       │       → [coord1, coord2, ...]    │    │
│       │                                  │    │
│       ├── calculate_position(            │    │
│       │       route, elapsed_time)       │    │
│       │       → { lat, lng, speed }      │    │
│       │                                  │    │
│       └── save_location(truck_id,        │    │
│               lat, lng, speed)           │    │
│               → TruckLocations INSERT    │    │
└──────────────────────────────────────────┘    │
```

---

## 3. Simülasyon Akışı

### 3.1 Backend Tarafı (gps_service.py)

```python
class GPSSimulator:
    """GPS simülasyon motoru."""

    def __init__(self):
        self.active_simulations = {}  # truck_id → SimulationState

    def start_simulation(self, truck_id, route_coordinates):
        """Kamyon için simülasyonu başlatır."""
        self.active_simulations[truck_id] = {
            'coordinates': route_coordinates,
            'current_index': 0,
            'started_at': datetime.now(),
            'status': 'running'
        }

    def get_current_position(self, truck_id):
        """Kamyonun mevcut simüle pozisyonunu döner."""
        sim = self.active_simulations.get(truck_id)
        if not sim or sim['status'] != 'running':
            return None

        coords = sim['coordinates']
        idx = sim['current_index']

        if idx >= len(coords) - 1:
            sim['status'] = 'completed'
            return {
                'lat': coords[-1][0],
                'lng': coords[-1][1],
                'speed': 0,
                'completed': True
            }

        # Mevcut ve sonraki koordinat arasında interpolasyon
        current = coords[idx]
        next_point = coords[idx + 1]
        progress = self._calculate_progress(sim)

        lat = current[0] + (next_point[0] - current[0]) * progress
        lng = current[1] + (next_point[1] - current[1]) * progress
        speed = self._calculate_speed(current, next_point)

        # İlerleme tamamlandıysa sonraki noktaya geç
        if progress >= 1.0:
            sim['current_index'] += 1

        return {
            'lat': round(lat, 6),
            'lng': round(lng, 6),
            'speed': round(speed, 1),
            'completed': False
        }

    def _calculate_progress(self, sim):
        """Segment içindeki ilerleme oranını hesaplar (0.0-1.0)."""
        elapsed = (datetime.now() - sim['started_at']).total_seconds()
        segment_duration = 2.0  # Her segment 2 saniye
        total_elapsed_segments = elapsed / segment_duration
        return total_elapsed_segments - sim['current_index']

    def _calculate_speed(self, point_a, point_b):
        """İki nokta arası tahmini hız (km/h)."""
        from math import radians, sin, cos, sqrt, atan2

        R = 6371  # Dünya yarıçapı (km)
        lat1, lng1 = radians(point_a[0]), radians(point_a[1])
        lat2, lng2 = radians(point_b[0]), radians(point_b[1])

        dlat = lat2 - lat1
        dlng = lng2 - lng1

        a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlng/2)**2
        c = 2 * atan2(sqrt(a), sqrt(1-a))
        distance_km = R * c

        speed = (distance_km / 2.0) * 3600  # 2 saniyede kat edilen mesafe → km/h
        return min(speed, 60)  # Max 60 km/h
```

### 3.2 Frontend Tarafı (map.js)

```javascript
class TruckAnimator {
    constructor(map) {
        this.map = map;
        this.markers = {};
        this.polylines = {};
        this.intervalId = null;
    }

    start() {
        // Her 2 saniyede bir güncelleme
        this.intervalId = setInterval(() => {
            this.updatePositions();
        }, 2000);
    }

    stop() {
        if (this.intervalId) {
            clearInterval(this.intervalId);
            this.intervalId = null;
        }
    }

    async updatePositions() {
        try {
            const response = await api.get('/trucks/location');
            const locations = response.data.locations;

            locations.forEach(loc => {
                this.updateMarker(loc);
            });
        } catch (error) {
            console.error('Konum güncellemesi başarısız:', error);
        }
    }

    updateMarker(location) {
        const { truck_id, latitude, longitude, plate, speed, status } = location;
        const newLatLng = [latitude, longitude];

        if (this.markers[truck_id]) {
            // Mevcut marker'ı güncelle (smooth transition)
            this.markers[truck_id].setLatLng(newLatLng);
            this.updatePopup(truck_id, location);
        } else {
            // Yeni marker oluştur
            const marker = L.marker(newLatLng, {
                icon: this.createTruckIcon(status)
            }).addTo(this.map);

            marker.bindPopup(this.createPopupContent(location));
            this.markers[truck_id] = marker;
        }
    }

    createTruckIcon(status) {
        const colors = {
            active: '#16a34a',
            idle: '#6b7280',
            maintenance: '#f59e0b',
            broken: '#dc2626'
        };

        return L.divIcon({
            className: 'truck-marker-icon',
            html: `<div style="
                background: ${colors[status] || '#6b7280'};
                width: 32px; height: 32px;
                border-radius: 50%;
                display: flex; align-items: center; justify-content: center;
                border: 3px solid white;
                box-shadow: 0 2px 8px rgba(0,0,0,0.3);
            "><i class="bi bi-truck" style="color:white;font-size:14px;"></i></div>`,
            iconSize: [32, 32],
            iconAnchor: [16, 16]
        });
    }

    createPopupContent(loc) {
        return `
            <div class="truck-popup">
                <strong>${loc.plate}</strong><br>
                <span>Hız: ${loc.speed} km/h</span><br>
                <span>Durum: ${loc.status}</span><br>
                <small>${new Date(loc.timestamp).toLocaleTimeString('tr-TR')}</small>
            </div>
        `;
    }
}
```

---

## 4. Hareket Parametreleri

| Parametre | Değer | Açıklama |
|-----------|-------|----------|
| Güncelleme aralığı | 2000 ms | Her 2 saniyede konum değişimi |
| Segment süresi | 2 saniye | İki koordinat arası geçiş süresi |
| Maksimum hız | 60 km/h | Simülasyon hız limiti |
| İnterpolasyon | Lineer | Noktalar arası düzgün geçiş |
| Rota tekrarı | Hayır | Rota bitince durur |

---

## 5. Örnek Rota Verileri

### İstanbul – Kadıköy → Beşiktaş

```json
{
    "route_id": 1,
    "route_name": "Kadıköy-Beşiktaş Hattı",
    "coordinates": [
        [40.9923, 29.0295],
        [40.9960, 29.0240],
        [41.0010, 29.0180],
        [41.0055, 29.0130],
        [41.0100, 29.0090],
        [41.0150, 29.0070],
        [41.0200, 29.0060],
        [41.0250, 29.0050],
        [41.0300, 29.0045],
        [41.0350, 29.0048],
        [41.0422, 29.0048]
    ]
}
```

### İstanbul – Üsküdar → Şişli

```json
{
    "route_id": 2,
    "route_name": "Üsküdar-Şişli Hattı",
    "coordinates": [
        [41.0261, 29.0155],
        [41.0290, 29.0100],
        [41.0330, 29.0050],
        [41.0370, 29.0010],
        [41.0420, 28.9970],
        [41.0470, 28.9940],
        [41.0520, 28.9910],
        [41.0560, 28.9890],
        [41.0602, 28.9873]
    ]
}
```

---

## 6. Konum Log Kayıt Stratejisi

Her konum güncellemesinde `TruckLocations` tablosuna kayıt eklenir:

```python
def log_position(self, truck_id, lat, lng, speed):
    """Konum verisini veritabanına kaydeder."""
    location = TruckLocation(
        truck_id=truck_id,
        latitude=lat,
        longitude=lng,
        speed=speed,
        timestamp=datetime.now()
    )
    db.session.add(location)
    db.session.commit()
```

### Log Temizleme (Cron Job)

```sql
-- 30 günden eski logları sil
DELETE FROM TruckLocations
WHERE timestamp < DATE_SUB(NOW(), INTERVAL 30 DAY);
```

---

## 7. Rota Polyline Çizimi

```javascript
function drawRoute(coordinates) {
    const polyline = L.polyline(coordinates, {
        color: '#2563eb',
        weight: 4,
        opacity: 0.7,
        dashArray: '10, 10',
        lineCap: 'round'
    }).addTo(map);

    // Rota sınırlarına zoom
    map.fitBounds(polyline.getBounds(), { padding: [50, 50] });
    return polyline;
}
```

---

## 8. Simülasyon Durumları

```
[IDLE] ──start──► [RUNNING] ──complete──► [COMPLETED]
                      │                        │
                      ├──pause──► [PAUSED]      │
                      │              │           │
                      │   resume ◄───┘           │
                      │                          │
                      └──error──► [ERROR]        │
                                                 │
                      restart ◄──────────────────┘
```

| Durum | Açıklama |
|-------|----------|
| `IDLE` | Simülasyon henüz başlamadı |
| `RUNNING` | Kamyon rota üzerinde hareket ediyor |
| `PAUSED` | Simülasyon duraklatıldı |
| `COMPLETED` | Rota tamamlandı |
| `ERROR` | Hata oluştu |
