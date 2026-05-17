"""
Regenerate seeded Tarsus routes with OpenRouteService road geometry.

Run inside the backend container after loading database/seed.sql:
    python scripts/regenerate_tarsus_openroute_routes.py
"""
import json
import os
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import pymysql


DEPOT = [36.9180, 34.8958]
REQUEST_DELAY_SECONDS = float(os.environ.get('ORS_REQUEST_DELAY_SECONDS', '3.0'))
ORS_URL = 'https://api.openrouteservice.org/v2/directions/driving-car/geojson'

NEIGHBORHOODS = {
    1: ('Atat\u00fcrk', 36.9355, 34.8630),
    2: ('Kaleburcu', 36.9233, 34.8468),
    3: ('\u015eehitler Tepesi', 36.9300, 34.8735),
    4: ('K\u0131rklars\u0131rt\u0131', 36.9405, 34.8860),
    5: ('Ak\u015femsettin', 36.9330, 34.8945),
    6: ('Fahrettin Pa\u015fa', 36.9350, 34.9075),
    7: ('Kemalpa\u015fa', 36.9290, 34.9150),
    8: ('H\u00fcrriyet', 36.9250, 34.9035),
    9: ('Yeni', 36.9235, 34.8890),
    10: ('Ergenekon', 36.9190, 34.8678),
    11: ('Gaziler', 36.9135, 34.8790),
    12: ('Altayl\u0131lar', 36.9110, 34.8685),
    13: ('Mithatpa\u015fa', 36.9045, 34.8825),
    14: ('Gazipa\u015fa', 36.8990, 34.8740),
    15: ('\u00d6\u011fretmenler', 36.8998, 34.8950),
    16: ('\u015eehitishak', 36.9125, 34.8975),
    17: ('Eski \u00d6merli', 36.9128, 34.9055),
    18: ('Tarsus Merkez', 36.9180, 34.8958),
    19: ('G\u00f6zkule', 36.9060, 34.9055),
    20: ('Girne', 36.8995, 34.9085),
    21: ('Barbaros', 36.8915, 34.8975),
    22: ('Bah\u00e7e', 36.8935, 34.9120),
    23: ('Yunus Emre', 36.8860, 34.8855),
    24: ('Ye\u015filevler', 36.8838, 34.9235),
    25: ('Fatih', 36.9135, 34.9205),
    26: ('Fevzi \u00c7akmak', 36.9190, 34.9225),
    27: ('Tozkoparan Zahit', 36.9225, 34.9348),
    28: ('Yarbay \u015eemsettin', 36.9308, 34.9440),
    29: ('Ferahim \u015ealvuz', 36.9185, 34.9535),
    30: ('82 Evler', 36.9055, 34.9420),
    31: ('\u015eahin', 36.9000, 34.9400),
    32: ('\u0130ncirlikuyu', 36.9550, 34.8915),
    33: ('Bolatl\u0131', 36.9440, 34.9285),
    34: ('Mahmuta\u011fa', 36.9300, 34.9960),
    35: ('Heleke', 36.8870, 34.9945),
    36: ('Halita\u011fa', 36.8750, 34.9650),
    37: ('Manta\u015f', 36.8810, 34.9300),
}


def main():
    api_key = os.environ.get('ORS_API_KEY')
    if not api_key:
        raise SystemExit('ORS_API_KEY is required')

    conn = pymysql.connect(
        host=os.environ.get('MYSQL_HOST', 'db'),
        port=int(os.environ.get('MYSQL_PORT', '3306')),
        user=os.environ.get('MYSQL_USER', 'akilli_belediye_user'),
        password=os.environ.get('MYSQL_PASSWORD', 'AkilliBelediye2026!'),
        database=os.environ.get('MYSQL_DATABASE', 'akilli_belediye'),
        charset='utf8mb4',
        autocommit=False,
    )

    updated = []
    failed = []
    try:
        for route_id, (district, lat, lng) in NEIGHBORHOODS.items():
            try:
                coords, distance_km = fetch_route(api_key, district, lat, lng)
                update_route(conn, route_id, district, coords, distance_km)
                updated.append(route_id)
                print(f'OK {route_id:02d} {district}: {len(coords)} points, {distance_km} km')
            except (HTTPError, URLError, TimeoutError, ValueError, KeyError, IndexError) as exc:
                conn.rollback()
                failed.append((route_id, district, str(exc)))
                print(f'FAIL {route_id:02d} {district}: {exc}')
            time.sleep(REQUEST_DELAY_SECONDS)
    finally:
        conn.close()

    print(json.dumps({'updated': len(updated), 'failed': failed}, ensure_ascii=False))
    if failed:
        raise SystemExit(1)


def fetch_route(api_key, district, lat, lng):
    points = [DEPOT, [lat, lng], DEPOT]
    if district == 'Tarsus Merkez':
        points = [[36.9180, 34.8958], [36.9210, 34.9010], [36.9135, 34.9015], DEPOT]

    body = json.dumps({
        'coordinates': [[point[1], point[0]] for point in points],
        'instructions': False,
        'preference': 'fastest',
        'geometry_simplify': False,
    }).encode('utf-8')
    req = Request(
        ORS_URL,
        data=body,
        headers={
            'Authorization': api_key,
            'Content-Type': 'application/json',
            'Accept': 'application/json, application/geo+json',
        },
        method='POST',
    )
    with urlopen(req, timeout=25) as resp:
        data = json.loads(resp.read().decode('utf-8'))

    feature = data['features'][0]
    coordinates = [
        [round(coord[1], 6), round(coord[0], 6)]
        for coord in feature['geometry']['coordinates']
    ]
    distance_km = round(feature['properties']['summary']['distance'] / 1000, 2)
    if len(coordinates) < 2:
        raise ValueError('ORS returned an empty route')
    return coordinates, distance_km


def update_route(conn, route_id, district, coords, distance_km):
    with conn.cursor() as cur:
        cur.execute(
            """UPDATE Routes
               SET route_name=%s,
                   district=%s,
                   coordinates=%s,
                   estimated_distance=%s,
                   start_lat=%s,
                   start_lng=%s,
                   end_lat=%s,
                   end_lng=%s
               WHERE route_id=%s""",
            (
                f'{district} Mahallesi OpenRoute hızlı toplama rotası',
                district,
                json.dumps(coords, ensure_ascii=False),
                distance_km,
                coords[0][0],
                coords[0][1],
                coords[-1][0],
                coords[-1][1],
                route_id,
            ),
        )
    conn.commit()


if __name__ == '__main__':
    main()
