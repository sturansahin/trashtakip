"""
Akıllı Belediye – GPS Simülasyon Motoru
Rota koordinatları üzerinde gerçekçi hareket simülasyonu
"""
import logging
from datetime import datetime
from math import radians, sin, cos, sqrt, atan2
from app import db
from models.truck_location import TruckLocation

logger = logging.getLogger(__name__)


class GPSSimulator:
    """
    In-memory GPS simülasyon motoru.
    Her kamyon için rota üzerinde zamanlı hareket üretir.
    """

    def __init__(self):
        self.active_simulations = {}  # truck_id → SimulationState

    def start_simulation(self, truck_id, route_coordinates):
        """Kamyon için simülasyonu başlatır."""
        if not route_coordinates or len(route_coordinates) < 2:
            logger.warning(f"Insufficient coordinates for truck {truck_id}")
            return False

        self.active_simulations[truck_id] = {
            'coordinates': route_coordinates,
            'current_index': 0,
            'started_at': datetime.now(),
            'status': 'running'
        }
        logger.info(f"Simulation started: truck={truck_id}, points={len(route_coordinates)}")
        return True

    def stop_simulation(self, truck_id):
        """Kamyon simülasyonunu durdurur."""
        if truck_id in self.active_simulations:
            self.active_simulations[truck_id]['status'] = 'stopped'
            logger.info(f"Simulation stopped: truck={truck_id}")
            return True
        return False

    def get_current_position(self, truck_id):
        """Kamyonun mevcut simüle pozisyonunu döner."""
        sim = self.active_simulations.get(truck_id)
        if not sim or sim['status'] != 'running':
            return None

        coords = sim['coordinates']
        idx = sim['current_index']

        # Rota tamamlandı mı?
        if idx >= len(coords) - 1:
            sim['status'] = 'completed'
            return {
                'lat': coords[-1][0],
                'lng': coords[-1][1],
                'speed': 0,
                'completed': True
            }

        # Mevcut ve sonraki koordinat arası interpolasyon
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

    def get_all_positions(self):
        """Tüm aktif simülasyonların mevcut konumlarını döner."""
        positions = {}
        for truck_id, sim in self.active_simulations.items():
            if sim['status'] == 'running':
                pos = self.get_current_position(truck_id)
                if pos:
                    positions[truck_id] = pos
        return positions

    def log_position(self, truck_id, lat, lng, speed):
        """Konum verisini veritabanına kaydeder."""
        try:
            location = TruckLocation(
                truck_id=truck_id,
                latitude=lat,
                longitude=lng,
                speed=speed,
                timestamp=datetime.now()
            )
            db.session.add(location)
            db.session.commit()
        except Exception as e:
            logger.error(f"Position log error: truck={truck_id}, error={e}")
            db.session.rollback()

    def _calculate_progress(self, sim):
        """Segment içindeki ilerleme oranını hesaplar (0.0-1.0)."""
        elapsed = (datetime.now() - sim['started_at']).total_seconds()
        segment_duration = 2.0  # Her segment 2 saniye
        total_elapsed_segments = elapsed / segment_duration
        return total_elapsed_segments - sim['current_index']

    def _calculate_speed(self, point_a, point_b):
        """İki nokta arası tahmini hız (km/h)."""
        R = 6371  # Dünya yarıçapı (km)
        lat1, lng1 = radians(point_a[0]), radians(point_a[1])
        lat2, lng2 = radians(point_b[0]), radians(point_b[1])

        dlat = lat2 - lat1
        dlng = lng2 - lng1

        a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlng / 2) ** 2
        c = 2 * atan2(sqrt(a), sqrt(1 - a))
        distance_km = R * c

        # 2 saniyede kat edilen mesafe → km/h
        speed = (distance_km / 2.0) * 3600
        return min(speed, 60)  # Max 60 km/h


# Singleton simulator instance
gps_simulator = GPSSimulator()
