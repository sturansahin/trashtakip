"""
Akıllı Belediye – GPS Routes
Konum sorgulama, güncelleme, geçmiş
"""
from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify, g
from app import db
from models.truck import Truck
from models.truck_location import TruckLocation
from models.assignment import Assignment
from routes.auth_routes import jwt_required, role_required
from services.gps_service import gps_simulator

gps_bp = Blueprint('gps', __name__)


@gps_bp.route('/location', methods=['GET'])
@jwt_required
def get_all_locations():
    """Tüm aktif kamyonların son konumları."""
    trucks = Truck.query.all()
    locations = []
    for truck in trucks:
        last_loc = TruckLocation.query.filter_by(truck_id=truck.truck_id).order_by(
            TruckLocation.timestamp.desc()
        ).first()
        if last_loc:
            locations.append({
                'truck_id': truck.truck_id,
                'plate': truck.plate,
                'model': truck.model,
                'status': truck.status,
                'latitude': last_loc.latitude,
                'longitude': last_loc.longitude,
                'speed': last_loc.speed,
                'timestamp': last_loc.timestamp.isoformat()
            })
    return jsonify({'success': True, 'data': {'locations': locations}}), 200


@gps_bp.route('/<int:truck_id>/location', methods=['GET'])
@jwt_required
def get_truck_location(truck_id):
    """Tek kamyonun son konumu."""
    truck = Truck.query.get_or_404(truck_id)
    last_loc = TruckLocation.query.filter_by(truck_id=truck_id).order_by(
        TruckLocation.timestamp.desc()
    ).first()
    if not last_loc:
        return jsonify({'success': True, 'data': None, 'message': 'Konum kaydı yok'}), 200
    return jsonify({
        'success': True,
        'data': {
            'truck_id': truck.truck_id, 'plate': truck.plate,
            'latitude': last_loc.latitude, 'longitude': last_loc.longitude,
            'speed': last_loc.speed, 'timestamp': last_loc.timestamp.isoformat()
        }
    }), 200


@gps_bp.route('/<int:truck_id>/location/history', methods=['GET'])
@jwt_required
def get_location_history(truck_id):
    """Kamyon konum geçmişi."""
    Truck.query.get_or_404(truck_id)
    hours = int(request.args.get('hours', 24))
    since = datetime.utcnow() - timedelta(hours=hours)
    locations = TruckLocation.query.filter(
        TruckLocation.truck_id == truck_id,
        TruckLocation.timestamp >= since
    ).order_by(TruckLocation.timestamp.desc()).limit(500).all()
    return jsonify({
        'success': True,
        'data': {'locations': [l.to_dict() for l in locations]}
    }), 200


@gps_bp.route('/location/update', methods=['POST'])
@role_required('admin')
def update_location():
    """GPS konum güncelle (simülasyon/sistem)."""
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
    return jsonify({'success': True, 'message': 'Konum güncellendi'}), 200


@gps_bp.route('/location/simulate', methods=['POST'])
@role_required('admin')
def start_simulation():
    """GPS simülasyonu başlat."""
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
        return jsonify({'success': False, 'error': {'code': 'BAD_REQUEST', 'message': 'Rota koordinatı yok'}}), 400
    gps_simulator.start_simulation(truck_id, coords)
    return jsonify({'success': True, 'message': 'Simülasyon başlatıldı'}), 200
