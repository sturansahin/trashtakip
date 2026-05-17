"""
Akilli Belediye - GPS simulasyon motoru.

Aktif atamasi olan kamyonlari rota koordinatlari uzerinde ilerletir,
konumlari periyodik olarak veritabanina yazar ve frontend'in sari
"gecilen rota" cizgisi icin iz koordinatlarini dondurur.
"""
import logging
from datetime import datetime, timedelta
from math import radians, sin, cos, sqrt, atan2

from flask import current_app

from app import db
from models.truck_location import TruckLocation

logger = logging.getLogger(__name__)


class GPSSimulator:
    """In-memory GPS simulation engine for active truck assignments."""

    def __init__(self):
        self.active_simulations = {}

    def start_simulation(self, truck_id, route_coordinates, route_id=None, loop=True, restart=False):
        coordinates = self._normalize_coordinates(route_coordinates)
        if not coordinates or len(coordinates) < 2:
            logger.warning("Insufficient coordinates for truck %s", truck_id)
            return False

        current = self.active_simulations.get(truck_id)
        if (
            current
            and current.get('status') == 'running'
            and current.get('route_id') == route_id
            and current.get('coordinates') == coordinates
            and not restart
        ):
            return True

        now = datetime.now()
        self.active_simulations[truck_id] = {
            'route_id': route_id,
            'coordinates': coordinates,
            'current_index': 0,
            'started_at': now,
            'segment_started_at': now,
            'last_logged_at': None,
            'trail_coordinates': [coordinates[0]],
            'loop': loop,
            'status': 'running'
        }
        logger.info("Simulation started: truck=%s, points=%s", truck_id, len(coordinates))
        return True

    def ensure_simulation(self, truck_id, route_coordinates, route_id=None, loop=True):
        return self.start_simulation(
            truck_id,
            route_coordinates,
            route_id=route_id,
            loop=loop,
            restart=False
        )

    def stop_simulation(self, truck_id):
        if truck_id in self.active_simulations:
            self.active_simulations[truck_id]['status'] = 'stopped'
            logger.info("Simulation stopped: truck=%s", truck_id)
            return True
        return False

    def get_current_position(self, truck_id):
        sim = self.active_simulations.get(truck_id)
        if not sim or sim['status'] != 'running':
            return None

        coords = sim['coordinates']
        self._advance_segments(sim)
        idx = sim['current_index']

        if idx >= len(coords) - 1:
            if sim.get('loop'):
                self._restart_loop(sim)
                idx = sim['current_index']
            else:
                sim['status'] = 'completed'
                sim['trail_coordinates'] = coords[:]
                return {
                    'lat': coords[-1][0],
                    'lng': coords[-1][1],
                    'speed': 0,
                    'completed': True,
                    'trail_coordinates': sim['trail_coordinates']
                }

        if idx >= len(coords) - 1:
            return {
                'lat': coords[-1][0],
                'lng': coords[-1][1],
                'speed': 0,
                'completed': True,
                'trail_coordinates': sim['trail_coordinates']
            }

        current = coords[idx]
        next_point = coords[idx + 1]
        progress = self._calculate_progress(sim)

        lat = current[0] + (next_point[0] - current[0]) * progress
        lng = current[1] + (next_point[1] - current[1]) * progress
        speed = self._calculate_speed(current, next_point)

        trail = sim['trail_coordinates'][:]
        current_position = [round(lat, 6), round(lng, 6)]
        if not trail or trail[-1] != current_position:
            trail.append(current_position)

        return {
            'lat': current_position[0],
            'lng': current_position[1],
            'speed': round(speed, 1),
            'completed': False,
            'trail_coordinates': trail
        }

    def get_position_for_elapsed(self, route_coordinates, elapsed_seconds, loop=True):
        """Worker bagimsiz rota konumu hesaplar."""
        coords = self._normalize_coordinates(route_coordinates)
        if not coords or len(coords) < 2:
            return None

        segment_duration = self._segment_duration_seconds()
        segment_count = len(coords) - 1
        route_duration = segment_count * segment_duration
        if route_duration <= 0:
            return None

        elapsed_seconds = max(float(elapsed_seconds), 0.0)
        if loop:
            elapsed_seconds = elapsed_seconds % route_duration
        elif elapsed_seconds >= route_duration:
            return {
                'lat': coords[-1][0],
                'lng': coords[-1][1],
                'speed': 0,
                'completed': True,
                'trail_coordinates': coords[:]
            }

        idx = min(int(elapsed_seconds // segment_duration), segment_count - 1)
        progress = (elapsed_seconds - (idx * segment_duration)) / segment_duration

        current = coords[idx]
        next_point = coords[idx + 1]
        lat = current[0] + (next_point[0] - current[0]) * progress
        lng = current[1] + (next_point[1] - current[1]) * progress
        current_position = [round(lat, 6), round(lng, 6)]

        trail = coords[:idx + 1]
        if not trail or trail[-1] != current_position:
            trail.append(current_position)

        return {
            'lat': current_position[0],
            'lng': current_position[1],
            'speed': round(self._calculate_speed(current, next_point), 1),
            'completed': False,
            'trail_coordinates': trail
        }

    def get_all_positions(self):
        positions = {}
        for truck_id, sim in self.active_simulations.items():
            if sim['status'] == 'running':
                pos = self.get_current_position(truck_id)
                if pos:
                    positions[truck_id] = pos
        return positions

    def log_position(self, truck_id, lat, lng, speed):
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
            self.mark_position_logged(truck_id)
        except Exception as exc:
            logger.error("Position log error: truck=%s, error=%s", truck_id, exc)
            db.session.rollback()

    def should_log_position(self, truck_id, min_interval_seconds=None):
        sim = self.active_simulations.get(truck_id)
        if not sim:
            return False

        if min_interval_seconds is None:
            min_interval_seconds = self._log_interval_seconds()

        last_logged_at = sim.get('last_logged_at')
        return (
            last_logged_at is None
            or datetime.now() - last_logged_at >= timedelta(seconds=min_interval_seconds)
        )

    def mark_position_logged(self, truck_id):
        sim = self.active_simulations.get(truck_id)
        if sim:
            sim['last_logged_at'] = datetime.now()

    def _calculate_progress(self, sim):
        elapsed = (datetime.now() - sim['segment_started_at']).total_seconds()
        return min(max(elapsed / self._segment_duration_seconds(), 0.0), 1.0)

    def _calculate_speed(self, point_a, point_b):
        earth_radius_km = 6371
        lat1, lng1 = radians(point_a[0]), radians(point_a[1])
        lat2, lng2 = radians(point_b[0]), radians(point_b[1])

        dlat = lat2 - lat1
        dlng = lng2 - lng1

        a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlng / 2) ** 2
        c = 2 * atan2(sqrt(a), sqrt(1 - a))
        distance_km = earth_radius_km * c

        speed = (distance_km / self._segment_duration_seconds()) * 3600
        return min(max(speed, 8), 45)

    def _advance_segments(self, sim):
        segment_duration = self._segment_duration_seconds()

        while sim['status'] == 'running':
            elapsed = (datetime.now() - sim['segment_started_at']).total_seconds()
            if elapsed < segment_duration:
                break

            next_index = sim['current_index'] + 1
            if next_index < len(sim['coordinates']):
                next_coord = sim['coordinates'][next_index]
                if sim['trail_coordinates'][-1] != next_coord:
                    sim['trail_coordinates'].append(next_coord)
                sim['current_index'] = next_index
                sim['segment_started_at'] += timedelta(seconds=segment_duration)
            else:
                sim['current_index'] = len(sim['coordinates']) - 1

            if sim['current_index'] >= len(sim['coordinates']) - 1:
                if sim.get('loop'):
                    self._restart_loop(sim)
                else:
                    sim['status'] = 'completed'
                break

    def _restart_loop(self, sim):
        start = sim['coordinates'][0]
        now = datetime.now()
        sim['current_index'] = 0
        sim['segment_started_at'] = now
        sim['started_at'] = now
        sim['trail_coordinates'] = [start]
        sim['status'] = 'running'

    def _segment_duration_seconds(self):
        try:
            return float(current_app.config.get('GPS_SEGMENT_DURATION_SECONDS', 4.0))
        except RuntimeError:
            return 4.0

    def _log_interval_seconds(self):
        try:
            return float(current_app.config.get('GPS_UPDATE_INTERVAL_SECONDS', 2.0))
        except RuntimeError:
            return 2.0

    def _normalize_coordinates(self, coordinates):
        normalized = []
        for point in coordinates or []:
            if not isinstance(point, (list, tuple)) or len(point) != 2:
                return []
            try:
                normalized.append([round(float(point[0]), 6), round(float(point[1]), 6)])
            except (TypeError, ValueError):
                return []
        return normalized


gps_simulator = GPSSimulator()
