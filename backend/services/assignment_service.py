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
ASSIGNABLE_TRUCK_STATUSES = ('idle', 'active')
AVAILABLE_DRIVER_STATUS = 'available'
BUSY_DRIVER_STATUS = 'busy'
INACTIVE_DRIVER_STATUS = 'inactive'
ASSIGNABLE_DRIVER_STATUSES = (AVAILABLE_DRIVER_STATUS,)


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
    assignments_by_truck = {}
    for assignment in query.order_by(Assignment.assignment_id).all():
        assignments_by_truck.setdefault(assignment.truck_id, []).append(assignment)
    return assignments_by_truck


def active_assignments_by_driver(assignment_date=None):
    query = Assignment.query.filter(Assignment.status.in_(ACTIVE_ASSIGNMENT_STATUSES))
    if assignment_date:
        query = query.filter(Assignment.assignment_date == assignment_date)
    assignments_by_driver = {}
    for assignment in query.order_by(Assignment.assignment_id).all():
        assignments_by_driver.setdefault(assignment.driver_id, []).append(assignment)
    return assignments_by_driver


def sync_driver_statuses_from_assignments(driver_ids=None):
    driver_query = Driver.query
    if driver_ids:
        driver_query = driver_query.filter(Driver.driver_id.in_(driver_ids))
    drivers = driver_query.all()
    if not drivers:
        return False

    in_progress_query = db.session.query(Assignment.driver_id).filter(
        Assignment.status == 'in_progress'
    )
    if driver_ids:
        in_progress_query = in_progress_query.filter(Assignment.driver_id.in_(driver_ids))
    busy_driver_ids = {
        row.driver_id for row in in_progress_query.distinct().all()
    }

    changed = False
    for driver in drivers:
        if not driver.is_active:
            next_status = INACTIVE_DRIVER_STATUS
        elif driver.driver_id in busy_driver_ids:
            next_status = BUSY_DRIVER_STATUS
        else:
            next_status = AVAILABLE_DRIVER_STATUS

        if driver.status != next_status:
            driver.status = next_status
            changed = True

    if changed:
        db.session.flush()
    return changed


def is_truck_available_for_assignment(truck, assignment_date, active_map=None):
    if truck.status not in ASSIGNABLE_TRUCK_STATUSES:
        return False
    return True


def is_driver_available_for_assignment(driver, assignment_date, active_map=None):
    if not driver.is_active or driver.status == INACTIVE_DRIVER_STATUS:
        return False
    if driver.status not in ASSIGNABLE_DRIVER_STATUSES:
        return False

    active_assignments = (
        active_map.get(driver.driver_id)
        if active_map is not None
        else Assignment.query.filter(
            Assignment.driver_id == driver.driver_id,
            Assignment.assignment_date == assignment_date,
            Assignment.status.in_(ACTIVE_ASSIGNMENT_STATUSES)
        ).order_by(Assignment.assignment_id).all()
    )
    return not bool(active_assignments)


def enrich_truck_dict(truck, assignment_date=None, active_map=None):
    payload = truck.to_dict()
    if assignment_date is None:
        assignment_date = date.today()
    active_assignments = (
        active_map.get(truck.truck_id)
        if active_map is not None
        else Assignment.query.filter(
            Assignment.truck_id == truck.truck_id,
            Assignment.assignment_date == assignment_date,
            Assignment.status.in_(ACTIVE_ASSIGNMENT_STATUSES)
        ).order_by(Assignment.assignment_id).all()
    )
    if active_assignments and not isinstance(active_assignments, list):
        active_assignments = [active_assignments]
    active_assignments = active_assignments or []
    payload['current_assignment_id'] = (
        active_assignments[0].assignment_id if active_assignments else None
    )
    payload['current_assignment_count'] = len(active_assignments)
    payload['is_available_for_assignment'] = (
        truck.status in ASSIGNABLE_TRUCK_STATUSES
    )
    if truck.status in ('maintenance', 'broken'):
        payload['availability_status'] = truck.status
    elif active_assignments:
        payload['availability_status'] = 'assigned'
    elif payload['is_available_for_assignment']:
        payload['availability_status'] = 'available'
    else:
        payload['availability_status'] = 'busy'
    return payload


def enrich_driver_dict(driver, assignment_date=None, active_map=None):
    payload = driver.to_dict()
    if assignment_date is None:
        assignment_date = date.today()
    active_assignments = (
        active_map.get(driver.driver_id)
        if active_map is not None
        else Assignment.query.filter(
            Assignment.driver_id == driver.driver_id,
            Assignment.assignment_date == assignment_date,
            Assignment.status.in_(ACTIVE_ASSIGNMENT_STATUSES)
        ).order_by(Assignment.assignment_id).all()
    )
    if active_assignments and not isinstance(active_assignments, list):
        active_assignments = [active_assignments]
    active_assignments = active_assignments or []

    in_progress_assignments = Assignment.query.filter(
        Assignment.driver_id == driver.driver_id,
        Assignment.status == 'in_progress'
    ).order_by(Assignment.assignment_id).all()
    current_assignments = in_progress_assignments or active_assignments

    payload['current_assignment_id'] = (
        current_assignments[0].assignment_id if current_assignments else None
    )
    payload['current_assignment_count'] = len(current_assignments)
    payload['is_available_for_assignment'] = is_driver_available_for_assignment(
        driver,
        assignment_date,
        active_map
    )
    if not driver.is_active or driver.status == INACTIVE_DRIVER_STATUS:
        payload['availability_status'] = 'inactive'
    elif in_progress_assignments:
        payload['availability_status'] = 'busy'
    elif active_assignments:
        payload['availability_status'] = 'assigned'
    elif driver.status == BUSY_DRIVER_STATUS:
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


def assert_can_create_assignment(truck, driver, route_id, assignment_date):
    if truck.status not in ASSIGNABLE_TRUCK_STATUSES:
        raise AssignmentRuleError(
            409,
            'CONFLICT',
            f'Kamyon atamaya uygun degil. Mevcut durum: {truck.status}'
        )
    if not driver.is_active or driver.status == INACTIVE_DRIVER_STATUS:
        raise AssignmentRuleError(409, 'CONFLICT', 'Sofor aktif degil')
    if driver.status == BUSY_DRIVER_STATUS:
        raise AssignmentRuleError(409, 'CONFLICT', 'Sofor su anda seferde')

    existing_driver_assignment = get_active_assignment_for_driver(
        driver.driver_id,
        assignment_date
    )
    if existing_driver_assignment:
        raise AssignmentRuleError(
            409,
            'CONFLICT',
            'Sofor secilen tarihte zaten aktif bir atamada'
        )

    existing_route_assignment = Assignment.query.filter(
        Assignment.route_id == route_id,
        Assignment.assignment_date == assignment_date,
        Assignment.status.in_(ACTIVE_ASSIGNMENT_STATUSES)
    ).first()
    if existing_route_assignment:
        raise AssignmentRuleError(
            409,
            'CONFLICT',
            'Bu rota secilen tarihte zaten aktif bir ekibe atanmis'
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
    assert_can_create_assignment(truck, driver, route_id, assignment_date)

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
        driver.status = BUSY_DRIVER_STATUS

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
    if not driver.is_active or driver.status == INACTIVE_DRIVER_STATUS:
        raise AssignmentRuleError(409, 'CONFLICT', 'Sofor aktif degil')

    driver_assignment = Assignment.query.filter(
        Assignment.driver_id == assignment.driver_id,
        Assignment.assignment_date == assignment.assignment_date,
        Assignment.status.in_(ACTIVE_ASSIGNMENT_STATUSES),
        Assignment.assignment_id != assignment.assignment_id
    ).first()
    if driver_assignment:
        raise AssignmentRuleError(
            409,
            'CONFLICT',
            'Sofor secilen tarihte baska aktif atamada kullaniliyor'
        )

    route_assignment = Assignment.query.filter(
        Assignment.route_id == assignment.route_id,
        Assignment.assignment_date == assignment.assignment_date,
        Assignment.status.in_(ACTIVE_ASSIGNMENT_STATUSES),
        Assignment.assignment_id != assignment.assignment_id
    ).first()
    if route_assignment:
        raise AssignmentRuleError(
            409,
            'CONFLICT',
            'Bu rota secilen tarihte baska aktif atamada kullaniliyor'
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


def sync_driver_status_after_assignment(assignment):
    driver = assignment.driver
    if not driver:
        return

    if not driver.is_active:
        driver.status = INACTIVE_DRIVER_STATUS
        return

    has_in_progress = Assignment.query.filter(
        Assignment.driver_id == assignment.driver_id,
        Assignment.status == 'in_progress'
    ).first() is not None

    driver.status = BUSY_DRIVER_STATUS if has_in_progress else AVAILABLE_DRIVER_STATUS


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
    sync_driver_status_after_assignment(assignment)
    db.session.flush()
    return assignment


def error_payload(error):
    return {'success': False, 'error': {'code': error.code, 'message': error.message}}
