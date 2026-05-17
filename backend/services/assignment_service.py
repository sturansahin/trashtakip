"""
Central assignment business rules.

This module keeps truck/driver availability and assignment status transitions
in one place so every API entry point enforces the same rules.
"""
from datetime import date, datetime

from app import db
from models.assignment import Assignment
from models.driver import Driver
from models.route import Route
from models.truck import Truck

ACTIVE_ASSIGNMENT_STATUSES = ('pending', 'in_progress')
VALID_ASSIGNMENT_STATUSES = ('pending', 'in_progress', 'completed', 'cancelled')
TERMINAL_ASSIGNMENT_STATUSES = ('completed', 'cancelled')
AVAILABLE_TRUCK_STATUS = 'idle'


class AssignmentRuleError(Exception):
    """Business-rule error that can be converted to a JSON API response."""

    def __init__(self, status_code, code, message):
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message


def parse_assignment_date(value, field_name='assignment_date'):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if not value:
        raise AssignmentRuleError(400, 'VALIDATION_ERROR', f'{field_name} zorunlu')

    try:
        return date.fromisoformat(str(value))
    except (TypeError, ValueError):
        raise AssignmentRuleError(
            400,
            'VALIDATION_ERROR',
            f'{field_name} YYYY-MM-DD formatinda olmali'
        )


def parse_optional_assignment_date(value):
    if not value:
        return date.today()
    return parse_assignment_date(value)


def parse_int(value, field_name):
    if value in (None, ''):
        raise AssignmentRuleError(400, 'VALIDATION_ERROR', f'{field_name} zorunlu')
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        raise AssignmentRuleError(400, 'VALIDATION_ERROR', f'{field_name} sayisal olmali')
    if parsed <= 0:
        raise AssignmentRuleError(400, 'VALIDATION_ERROR', f'{field_name} pozitif olmali')
    return parsed


def parse_assignment_payload(data):
    return {
        'truck_id': parse_int(data.get('truck_id'), 'truck_id'),
        'driver_id': parse_int(data.get('driver_id'), 'driver_id'),
        'route_id': parse_int(data.get('route_id'), 'route_id'),
        'assignment_date': parse_assignment_date(data.get('assignment_date'))
    }


def get_active_assignment_for_truck(truck_id, assignment_date, exclude_assignment_id=None):
    query = Assignment.query.filter(
        Assignment.truck_id == truck_id,
        Assignment.assignment_date == assignment_date,
        Assignment.status.in_(ACTIVE_ASSIGNMENT_STATUSES)
    )
    if exclude_assignment_id:
        query = query.filter(Assignment.assignment_id != exclude_assignment_id)
    return query.first()


def get_active_assignment_for_driver(driver_id, assignment_date, exclude_assignment_id=None):
    query = Assignment.query.filter(
        Assignment.driver_id == driver_id,
        Assignment.assignment_date == assignment_date,
        Assignment.status.in_(ACTIVE_ASSIGNMENT_STATUSES)
    )
    if exclude_assignment_id:
        query = query.filter(Assignment.assignment_id != exclude_assignment_id)
    return query.first()


def active_assignments_by_truck(assignment_date=None):
    query = Assignment.query.filter(Assignment.status.in_(ACTIVE_ASSIGNMENT_STATUSES))
    if assignment_date:
        query = query.filter(Assignment.assignment_date == assignment_date)
    return {assignment.truck_id: assignment for assignment in query.all()}


def active_assignments_by_driver(assignment_date=None):
    query = Assignment.query.filter(Assignment.status.in_(ACTIVE_ASSIGNMENT_STATUSES))
    if assignment_date:
        query = query.filter(Assignment.assignment_date == assignment_date)
    return {assignment.driver_id: assignment for assignment in query.all()}


def is_truck_available_for_assignment(truck, assignment_date, active_map=None):
    if truck.status != AVAILABLE_TRUCK_STATUS:
        return False
    assignment = (
        active_map.get(truck.truck_id)
        if active_map is not None
        else get_active_assignment_for_truck(truck.truck_id, assignment_date)
    )
    return assignment is None


def is_driver_available_for_assignment(driver, assignment_date, active_map=None):
    if not driver.is_active:
        return False
    assignment = (
        active_map.get(driver.driver_id)
        if active_map is not None
        else get_active_assignment_for_driver(driver.driver_id, assignment_date)
    )
    return assignment is None


def enrich_truck_dict(truck, assignment_date=None, active_map=None):
    payload = truck.to_dict()
    if assignment_date is None:
        assignment_date = date.today()
    active_assignment = (
        active_map.get(truck.truck_id)
        if active_map is not None
        else get_active_assignment_for_truck(truck.truck_id, assignment_date)
    )
    payload['current_assignment_id'] = (
        active_assignment.assignment_id if active_assignment else None
    )
    payload['is_available_for_assignment'] = (
        truck.status == AVAILABLE_TRUCK_STATUS and active_assignment is None
    )
    if truck.status in ('maintenance', 'broken'):
        payload['availability_status'] = truck.status
    elif payload['is_available_for_assignment']:
        payload['availability_status'] = 'available'
    else:
        payload['availability_status'] = 'busy'
    return payload


def enrich_driver_dict(driver, assignment_date=None, active_map=None):
    payload = driver.to_dict()
    if assignment_date is None:
        assignment_date = date.today()
    active_assignment = (
        active_map.get(driver.driver_id)
        if active_map is not None
        else get_active_assignment_for_driver(driver.driver_id, assignment_date)
    )
    payload['current_assignment_id'] = (
        active_assignment.assignment_id if active_assignment else None
    )
    payload['is_available_for_assignment'] = (
        driver.is_active and active_assignment is None
    )
    if not driver.is_active:
        payload['availability_status'] = 'inactive'
    elif active_assignment:
        payload['availability_status'] = 'busy'
    else:
        payload['availability_status'] = 'available'
    return payload


def lock_truck(truck_id):
    return Truck.query.filter_by(truck_id=truck_id).with_for_update().first()


def lock_driver(driver_id):
    return Driver.query.filter_by(driver_id=driver_id).with_for_update().first()


def assert_route_exists(route_id):
    route = Route.query.get(route_id)
    if not route:
        raise AssignmentRuleError(404, 'NOT_FOUND', 'Rota bulunamadi')
    return route


def assert_can_create_assignment(truck, driver, assignment_date):
    if truck.status != AVAILABLE_TRUCK_STATUS:
        raise AssignmentRuleError(
            409,
            'CONFLICT',
            f'Kamyon musait degil. Mevcut durum: {truck.status}'
        )
    if not driver.is_active:
        raise AssignmentRuleError(409, 'CONFLICT', 'Sofor aktif degil')

    truck_assignment = get_active_assignment_for_truck(truck.truck_id, assignment_date)
    if truck_assignment:
        raise AssignmentRuleError(
            409,
            'CONFLICT',
            'Bu kamyonun secilen tarihte aktif atamasi var'
        )

    driver_assignment = get_active_assignment_for_driver(driver.driver_id, assignment_date)
    if driver_assignment:
        raise AssignmentRuleError(
            409,
            'CONFLICT',
            'Bu soforun secilen tarihte aktif atamasi var'
        )

    existing_truck_assignment = Assignment.query.filter_by(
        truck_id=truck.truck_id,
        assignment_date=assignment_date
    ).first()
    if existing_truck_assignment:
        raise AssignmentRuleError(
            409,
            'CONFLICT',
            'Bu kamyon secilen tarihte zaten atanmis'
        )


def create_assignment_from_payload(data, created_by, initial_status='in_progress'):
    payload = parse_assignment_payload(data)
    return create_assignment(
        truck_id=payload['truck_id'],
        driver_id=payload['driver_id'],
        route_id=payload['route_id'],
        assignment_date=payload['assignment_date'],
        created_by=created_by,
        initial_status=initial_status
    )


def create_assignment(truck_id, driver_id, route_id, assignment_date, created_by,
                      initial_status='in_progress'):
    if initial_status not in ('pending', 'in_progress'):
        raise AssignmentRuleError(400, 'VALIDATION_ERROR', 'Gecersiz baslangic durumu')

    truck = lock_truck(truck_id)
    if not truck:
        raise AssignmentRuleError(404, 'NOT_FOUND', 'Kamyon bulunamadi')

    driver = lock_driver(driver_id)
    if not driver:
        raise AssignmentRuleError(404, 'NOT_FOUND', 'Sofor bulunamadi')

    assert_route_exists(route_id)
    assert_can_create_assignment(truck, driver, assignment_date)

    assignment = Assignment(
        truck_id=truck_id,
        driver_id=driver_id,
        route_id=route_id,
        assignment_date=assignment_date,
        status=initial_status,
        created_by=created_by
    )
    db.session.add(assignment)

    if initial_status == 'in_progress':
        truck.status = 'active'

    db.session.flush()
    return assignment


def assert_can_activate_assignment(assignment):
    truck = lock_truck(assignment.truck_id)
    driver = lock_driver(assignment.driver_id)

    if not truck:
        raise AssignmentRuleError(404, 'NOT_FOUND', 'Kamyon bulunamadi')
    if not driver:
        raise AssignmentRuleError(404, 'NOT_FOUND', 'Sofor bulunamadi')
    if truck.status in ('maintenance', 'broken'):
        raise AssignmentRuleError(
            409,
            'CONFLICT',
            f'Kamyon durumu uygun degil: {truck.status}'
        )
    if not driver.is_active:
        raise AssignmentRuleError(409, 'CONFLICT', 'Sofor aktif degil')

    truck_assignment = get_active_assignment_for_truck(
        assignment.truck_id,
        assignment.assignment_date,
        exclude_assignment_id=assignment.assignment_id
    )
    if truck_assignment:
        raise AssignmentRuleError(
            409,
            'CONFLICT',
            'Bu kamyonun secilen tarihte baska aktif atamasi var'
        )

    driver_assignment = get_active_assignment_for_driver(
        assignment.driver_id,
        assignment.assignment_date,
        exclude_assignment_id=assignment.assignment_id
    )
    if driver_assignment:
        raise AssignmentRuleError(
            409,
            'CONFLICT',
            'Bu soforun secilen tarihte baska aktif atamasi var'
        )


def sync_truck_status_after_assignment(assignment):
    truck = assignment.truck
    if not truck:
        return

    has_in_progress = Assignment.query.filter(
        Assignment.truck_id == assignment.truck_id,
        Assignment.status == 'in_progress'
    ).first() is not None

    if has_in_progress:
        if truck.status not in ('maintenance', 'broken'):
            truck.status = 'active'
    elif truck.status == 'active':
        truck.status = 'idle'


def update_assignment_status(assignment, new_status):
    if new_status not in VALID_ASSIGNMENT_STATUSES:
        raise AssignmentRuleError(
            400,
            'VALIDATION_ERROR',
            f'Gecerli durumlar: {VALID_ASSIGNMENT_STATUSES}'
        )

    if assignment.status in TERMINAL_ASSIGNMENT_STATUSES and assignment.status != new_status:
        raise AssignmentRuleError(
            409,
            'CONFLICT',
            'Tamamlanmis veya iptal edilmis atama yeniden acilamaz'
        )

    if new_status in ACTIVE_ASSIGNMENT_STATUSES:
        assert_can_activate_assignment(assignment)

    assignment.status = new_status
    sync_truck_status_after_assignment(assignment)
    db.session.flush()
    return assignment


def error_payload(error):
    return {'success': False, 'error': {'code': error.code, 'message': error.message}}
