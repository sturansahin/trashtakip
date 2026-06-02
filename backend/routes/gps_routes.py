"""
Akilli Belediye - GPS Routes.

Konum sorgulama, manuel konum guncelleme, gecmis ve rota tabanli
canli simulasyon endpoint'leri.
"""
from datetime import date, datetime, timedelta
from math import atan2, cos, radians, sin, sqrt

from flask import Blueprint, request, jsonify, current_app
from sqlalchemy import func

from app import db
from models.assignment import Assignment
from models.truck import Truck
from models.truck_location import TruckLocation
from routes.auth_routes import jwt_required, role_required
from services.gps_service import gps_simulator

gps_bp = Blueprint('gps', __name__)

GOLDEN_RATIO_FRACTION = 0.6180339887498949


def _active_assignments_by_truck():
    today = date.today()
    assignments = Assignment.query.filter(
        Assignment.assignment_date == today,
        Assignment.status == 'in_progress'
    ).order_by(Assignment.truck_id, Assignment.assignment_id).all()
    if not assignments:
        latest_active_date = db.session.query(func.max(Assignment.assignment_date)).filter(
            Assignment.assignment_date <= today,
            Assignment.status == 'in_progress'
        ).scalar()
        if latest_active_date:
            assignments = Assignment.query.filter(
                Assignment.assignment_date == latest_active_date,
                Assignment.status == 'in_progress'
            ).order_by(Assignment.truck_id, Assignment.assignment_id).all()

    assignments_by_truck = {}
    for assignment in assignments:
        assignments_by_truck.setdefault(assignment.truck_id, []).append(assignment)
    return assignments_by_truck


def _last_location(truck_id):
    return TruckLocation.query.filter_by(truck_id=truck_id).order_by(
        TruckLocation.timestamp.desc()
    ).first()


def _should_log_position(last_location, now):
    interval = float(current_app.config.get('GPS_UPDATE_INTERVAL_SECONDS', 2))
    return (
        last_location is None
        or (now - last_location.timestamp).total_seconds() >= interval
    )


def _distance_km(point_a, point_b):
    earth_radius_km = 6371
    lat1, lng1 = radians(point_a[0]), radians(point_a[1])
    lat2, lng2 = radians(point_b[0]), radians(point_b[1])
    dlat = lat2 - lat1
    dlng = lng2 - lng1
    a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlng / 2) ** 2
    c = 2 * atan2(sqrt(a), sqrt(1 - a))
    return earth_radius_km * c


def _service_route_coordinates(route_coords):
    if len(route_coords) < 8:
        return route_coords

    origin = route_coords[0]
    distances = [_distance_km(origin, point) for point in route_coords]
    max_distance = max(distances)
    if max_distance < 0.5:
        return route_coords

    min_service_distance = max(0.35, max_distance * 0.35)
    service_coords = [
        point for point, distance in zip(route_coords, distances)
        if distance >= min_service_distance
    ]
    if len(service_coords) >= 2:
        return service_coords

    start = max(len(route_coords) // 4, 0)
    end = max((len(route_coords) * 3) // 4, start + 2)
    middle_coords = route_coords[start:end]
    return middle_coords if len(middle_coords) >= 2 else route_coords


def _assignment_elapsed_seconds(assignments, now, truck_id, coordinate_count=None):
    started_values = [
        assignment.created_at
        for assignment in assignments
        if assignment.created_at is not None
    ]
    started_at = min(started_values) if started_values else datetime.combine(
        assignments[0].assignment_date,
        datetime.min.time()
    )
    if coordinate_count and coordinate_count > 1:
        segment_duration = float(current_app.config.get('GPS_SEGMENT_DURATION_SECONDS', 4.0))
        route_duration = (coordinate_count - 1) * segment_duration
        assignment_seed = sum(assignment.assignment_id for assignment in assignments)
        phase = ((truck_id * 17 + assignment_seed) * GOLDEN_RATIO_FRACTION) % 1
        phase_offset = route_duration * phase
    else:
        phase_offset = (truck_id % 13) * 1.15
    return (now - started_at).total_seconds() + phase_offset


def _route_coordinates(assignment):
    if not assignment or not assignment.route:
        return []
    return _service_route_coordinates(assignment.route.get_coordinates_list())


def _route_summary(assignments):
    return [
        {
            'assignment_id': assignment.assignment_id,
            'route_id': assignment.route_id,
            'route_name': assignment.route.route_name if assignment.route else None,
            'district': assignment.route.district if assignment.route else None
        }
        for assignment in assignments
    ]


def _build_route_plan(assignments):
    coordinates = []
    ranges = []

    for assignment in assignments:
        route_coords = _route_coordinates(assignment)
        if len(route_coords) < 2:
            continue

        before = len(coordinates)
        if coordinates and coordinates[-1] == route_coords[0]:
            start_segment = len(coordinates) - 1
            coordinates.extend(route_coords[1:])
        else:
            start_segment = len(coordinates)
            coordinates.extend(route_coords)

        end_segment = len(coordinates) - 2
        if end_segment >= start_segment:
            ranges.append({
                'start': start_segment,
                'end': end_segment,
                'assignment': assignment
            })
        elif before == 0 and len(coordinates) >= 2:
            ranges.append({'start': 0, 'end': 0, 'assignment': assignment})

    return coordinates, ranges


def _current_assignment_for_elapsed(ranges, coordinates, elapsed_seconds):
    if not ranges or len(coordinates) < 2:
        return None

    segment_duration = float(current_app.config.get('GPS_SEGMENT_DURATION_SECONDS', 4.0))
    route_duration = (len(coordinates) - 1) * segment_duration
    if route_duration <= 0:
        return ranges[0]['assignment']

    elapsed_seconds = max(float(elapsed_seconds), 0.0) % route_duration
    segment_index = min(int(elapsed_seconds // segment_duration), len(coordinates) - 2)
    for item in ranges:
        if item['start'] <= segment_index <= item['end']:
            return item['assignment']
    return ranges[-1]['assignment']


def _location_payload(truck, lat, lng, speed, timestamp, assignments=None, assignment=None, trail=None):
    assignments = assignments or ([assignment] if assignment else [])
    assignment = assignment or (assignments[0] if assignments else None)
    route = assignment.route if assignment and assignment.route else None
    return {
        'truck_id': truck.truck_id,
        'plate': truck.plate,
        'model': truck.model,
        'status': truck.status,
        'latitude': lat,
        'longitude': lng,
        'speed': speed,
        'timestamp': timestamp.isoformat() if hasattr(timestamp, 'isoformat') else timestamp,
        'assignment_id': assignment.assignment_id if assignment else None,
        'route_id': route.route_id if route else None,
        'route_name': route.route_name if route else None,
        'district': route.district if route else None,
        'route_count': len(assignments),
        'route_plan': _route_summary(assignments),
        'trail_coordinates': trail or []
    }


@gps_bp.route('/location', methods=['GET'])
@jwt_required
def get_all_locations():
    """Tum kamyonlarin son konumu ve aktif rota uzerindeki canli izleri."""
    active_map = _active_assignments_by_truck()
    trucks = Truck.query.order_by(Truck.truck_id).all()
    locations = []
    pending_logs = []
    now = datetime.now()

    for truck in trucks:
        assignments = active_map.get(truck.truck_id, [])
        last_loc = _last_location(truck.truck_id)
        simulated = None
        current_assignment = assignments[0] if assignments else None

        if assignments:
            coords, ranges = _build_route_plan(assignments)
            if coords:
                elapsed = _assignment_elapsed_seconds(
                    assignments,
                    now,
                    truck.truck_id,
                    coordinate_count=len(coords)
                )
                current_assignment = _current_assignment_for_elapsed(ranges, coords, elapsed)
                simulated = gps_simulator.get_position_for_elapsed(
                    coords,
                    elapsed,
                    loop=True
                )

        if simulated:
            lat = simulated['lat']
            lng = simulated['lng']
            speed = simulated['speed']
            trail = simulated.get('trail_coordinates', [])
            locations.append(_location_payload(
                truck,
                lat,
                lng,
                speed,
                now,
                assignments=assignments,
                assignment=current_assignment,
                trail=trail
            ))
            if _should_log_position(last_loc, now):
                pending_logs.append(TruckLocation(
                    truck_id=truck.truck_id,
                    latitude=lat,
                    longitude=lng,
                    speed=speed,
                    timestamp=now
                ))
            continue

        if last_loc:
            locations.append(_location_payload(
                truck,
                last_loc.latitude,
                last_loc.longitude,
                last_loc.speed,
                last_loc.timestamp,
                assignments=assignments,
                assignment=current_assignment,
                trail=[]
            ))

    if pending_logs:
        db.session.add_all(pending_logs)
        db.session.commit()

    return jsonify({'success': True, 'data': {'locations': locations}}), 200


@gps_bp.route('/<int:truck_id>/location', methods=['GET'])
@jwt_required
def get_truck_location(truck_id):
    """Tek kamyonun son konumu."""
    truck = Truck.query.get_or_404(truck_id)
    assignments = _active_assignments_by_truck().get(truck_id, [])
    current_assignment = assignments[0] if assignments else None
    if assignments:
        coords, ranges = _build_route_plan(assignments)
        if coords:
            now = datetime.now()
            elapsed = _assignment_elapsed_seconds(
                assignments,
                now,
                truck_id,
                coordinate_count=len(coords)
            )
            current_assignment = _current_assignment_for_elapsed(ranges, coords, elapsed)
            simulated = gps_simulator.get_position_for_elapsed(
                coords,
                elapsed,
                loop=True
            )
            if simulated:
                return jsonify({
                    'success': True,
                    'data': _location_payload(
                        truck,
                        simulated['lat'],
                        simulated['lng'],
                        simulated['speed'],
                        now,
                        assignments=assignments,
                        assignment=current_assignment,
                        trail=simulated.get('trail_coordinates', [])
                    )
                }), 200

    last_loc = _last_location(truck_id)
    if not last_loc:
        return jsonify({'success': True, 'data': None, 'message': 'Konum kaydi yok'}), 200

    return jsonify({
        'success': True,
        'data': _location_payload(
            truck,
            last_loc.latitude,
            last_loc.longitude,
            last_loc.speed,
            last_loc.timestamp,
            assignments=assignments,
            assignment=current_assignment,
            trail=[]
        )
    }), 200


@gps_bp.route('/<int:truck_id>/location/history', methods=['GET'])
@jwt_required
def get_location_history(truck_id):
    """Kamyon konum gecmisi."""
    Truck.query.get_or_404(truck_id)
    hours = int(request.args.get('hours', 24))
    since = datetime.utcnow() - timedelta(hours=hours)
    locations = TruckLocation.query.filter(
        TruckLocation.truck_id == truck_id,
        TruckLocation.timestamp >= since
    ).order_by(TruckLocation.timestamp.desc()).limit(500).all()
    return jsonify({
        'success': True,
        'data': {'locations': [location.to_dict() for location in locations]}
    }), 200


@gps_bp.route('/location/update', methods=['POST'])
@role_required('admin')
def update_location():
    """GPS konum guncelle (simulasyon/sistem)."""
    data = request.get_json()
    if not data:
        return jsonify({'success': False, 'error': {'code': 'BAD_REQUEST', 'message': 'JSON body gerekli'}}), 400

    truck_id = data.get('truck_id')
    lat = data.get('latitude')
    lng = data.get('longitude')
    speed = data.get('speed', 0)
    if not all([truck_id, lat, lng]):
        return jsonify({'success': False, 'error': {'code': 'VALIDATION_ERROR', 'message': 'truck_id, latitude, longitude zorunlu'}}), 400

    Truck.query.get_or_404(truck_id)
    location = TruckLocation(truck_id=truck_id, latitude=lat, longitude=lng, speed=speed)
    db.session.add(location)
    db.session.commit()
    gps_simulator.stop_simulation(int(truck_id))
    return jsonify({'success': True, 'message': 'Konum guncellendi'}), 200


@gps_bp.route('/location/simulate', methods=['POST'])
@role_required('admin')
def start_simulation():
    """Belirli bir kamyon icin GPS simulasyonu baslat."""
    data = request.get_json()
    if not data:
        return jsonify({'success': False, 'error': {'code': 'BAD_REQUEST', 'message': 'JSON body gerekli'}}), 400

    truck_id = data.get('truck_id')
    route_id = data.get('route_id')
    if not truck_id or not route_id:
        return jsonify({'success': False, 'error': {'code': 'VALIDATION_ERROR', 'message': 'truck_id ve route_id gerekli'}}), 400

    from models.route import Route

    route = Route.query.get_or_404(route_id)
    coords = route.get_coordinates_list()
    if not coords:
        return jsonify({'success': False, 'error': {'code': 'BAD_REQUEST', 'message': 'Rota koordinati yok'}}), 400

    gps_simulator.start_simulation(
        int(truck_id),
        coords,
        route_id=route.route_id,
        loop=bool(data.get('loop', True)),
        restart=True
    )
    return jsonify({'success': True, 'message': 'Simulasyon baslatildi'}), 200
