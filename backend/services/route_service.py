"""
Akıllı Belediye – Rota Servisi
OpenRouteService entegrasyonu ve mesafe hesaplama
"""
import logging
import requests
from math import radians, sin, cos, sqrt, atan2
from flask import current_app

logger = logging.getLogger(__name__)


def generate_route(start_coords, end_coords, points=None):
    """
    OpenRouteService API'sinden rota koordinatları alır.
    start_coords, end_coords: [latitude, longitude] formatında
    Returns: (coordinates_list, distance_km)
    """
    api_key = current_app.config.get('ORS_API_KEY', '')
    base_url = current_app.config.get('ORS_BASE_URL', 'https://api.openrouteservice.org/v2')

    if not api_key:
        raise Exception('ORS_API_KEY yapılandırılmamış')

    url = f"{base_url}/directions/driving-car/geojson"

    headers = {
        'Authorization': api_key,
        'Content-Type': 'application/json'
    }
    route_points = points or [start_coords, end_coords]
    body = {
        'coordinates': [
            [point[1], point[0]] for point in route_points  # ORS format: [lng, lat]
        ],
        'instructions': False
    }

    try:
        response = requests.post(url, json=body, headers=headers, timeout=10)
        response.raise_for_status()
        data = response.json()

        # ORS koordinatlarını [lat, lng] formatına çevir
        feature = data['features'][0]
        raw_coords = feature['geometry']['coordinates']
        coordinates = [[c[1], c[0]] for c in raw_coords]  # [lat, lng]
        distance_km = feature['properties']['summary']['distance'] / 1000

        logger.info(f"Route generated: {len(coordinates)} points, {distance_km:.2f} km")
        return coordinates, round(distance_km, 2)

    except requests.exceptions.Timeout:
        logger.error('ORS API timeout')
        raise Exception('OpenRouteService zaman aşımı')
    except requests.exceptions.RequestException as e:
        logger.error(f'ORS API error: {e}')
        raise Exception(f'OpenRouteService hatası: {str(e)}')
    except (KeyError, IndexError, TypeError) as e:
        logger.error(f'ORS response parse error: {e}')
        raise Exception('OpenRouteService cevabi beklenen rota formatinda degil')


def haversine_distance(lat1, lng1, lat2, lng2):
    """İki koordinat arasındaki mesafeyi km cinsinden hesaplar (Haversine formülü)."""
    R = 6371  # Dünya yarıçapı (km)
    lat1, lng1, lat2, lng2 = map(radians, [lat1, lng1, lat2, lng2])
    dlat = lat2 - lat1
    dlng = lng2 - lng1
    a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlng / 2) ** 2
    c = 2 * atan2(sqrt(a), sqrt(1 - a))
    return R * c
