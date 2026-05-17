"""
Assignment API integration tests.
"""
from datetime import date

from models.assignment import Assignment
from models.driver import Driver
from models.truck import Truck
from tests import auth_header, login_user


class TestAssignmentAvailability:
    def test_create_assignment_starts_task_and_marks_truck_active(self, client, db, seed_data):
        token = login_user(client, 'admin', 'Admin@2026!')
        truck_id = seed_data['truck'].truck_id

        res = client.post('/api/assignments', headers=auth_header(token), json={
            'truck_id': truck_id,
            'driver_id': seed_data['driver'].driver_id,
            'route_id': seed_data['route'].route_id,
            'assignment_date': date.today().isoformat()
        })

        assert res.status_code == 201
        body = res.get_json()
        assert body['data']['status'] == 'in_progress'
        assert Truck.query.get(truck_id).status == 'active'

    def test_can_assign_active_truck_to_additional_route(self, client, db, seed_data):
        token = login_user(client, 'admin', 'Admin@2026!')
        truck = seed_data['truck']
        truck.status = 'active'
        second_route = seed_data['route']
        db.session.commit()

        res = client.post('/api/assignments', headers=auth_header(token), json={
            'truck_id': truck.truck_id,
            'driver_id': seed_data['driver'].driver_id,
            'route_id': second_route.route_id,
            'assignment_date': date.today().isoformat()
        })

        assert res.status_code == 201

    def test_can_assign_same_driver_to_multiple_routes(self, client, db, seed_data):
        token = login_user(client, 'admin', 'Admin@2026!')
        busy_driver = seed_data['driver']
        second_truck = Truck(plate='34 TST 002', model='Second Truck', capacity=9000, status='idle')
        second_route = seed_data['route']
        db.session.add(second_truck)
        db.session.commit()

        first = client.post('/api/assignments', headers=auth_header(token), json={
            'truck_id': seed_data['truck'].truck_id,
            'driver_id': busy_driver.driver_id,
            'route_id': seed_data['route'].route_id,
            'assignment_date': date.today().isoformat()
        })
        assert first.status_code == 201

        from models.route import Route
        route = Route(
            route_name='Second Rota', district='Tarsus',
            estimated_distance=2.0,
            start_lat=36.91, start_lng=34.89,
            end_lat=36.92, end_lng=34.90,
            coordinates=[[36.91, 34.89], [36.92, 34.90]]
        )
        db.session.add(route)
        db.session.commit()

        second = client.post('/api/assignments', headers=auth_header(token), json={
            'truck_id': second_truck.truck_id,
            'driver_id': busy_driver.driver_id,
            'route_id': route.route_id,
            'assignment_date': date.today().isoformat()
        })

        assert second.status_code == 201

    def test_completing_assignment_releases_truck(self, client, db, seed_data):
        token = login_user(client, 'admin', 'Admin@2026!')
        truck_id = seed_data['truck'].truck_id
        assignment = Assignment(
            truck_id=truck_id,
            driver_id=seed_data['driver'].driver_id,
            route_id=seed_data['route'].route_id,
            assignment_date=date.today(),
            status='in_progress',
            created_by=seed_data['admin'].user_id
        )
        seed_data['truck'].status = 'active'
        db.session.add(assignment)
        db.session.commit()

        res = client.put(
            f'/api/assignments/{assignment.assignment_id}/status',
            headers=auth_header(token),
            json={'status': 'completed'}
        )

        assert res.status_code == 200
        assert Assignment.query.get(assignment.assignment_id).status == 'completed'
        assert Truck.query.get(truck_id).status == 'idle'

    def test_available_driver_filter_keeps_active_driver_with_existing_routes(self, client, db, seed_data):
        token = login_user(client, 'admin', 'Admin@2026!')
        assignment_date = date.today()
        assignment = Assignment(
            truck_id=seed_data['truck'].truck_id,
            driver_id=seed_data['driver'].driver_id,
            route_id=seed_data['route'].route_id,
            assignment_date=assignment_date,
            status='in_progress',
            created_by=seed_data['admin'].user_id
        )
        db.session.add(assignment)
        db.session.add(Driver(name='Free Driver', phone='+90 555 111 0002', license_type='CE', is_active=True))
        db.session.commit()

        res = client.get(
            f'/api/drivers?active=true&available=true&assignment_date={assignment_date.isoformat()}',
            headers=auth_header(token)
        )

        assert res.status_code == 200
        driver_ids = [driver['driver_id'] for driver in res.get_json()['data']['drivers']]
        assert seed_data['driver'].driver_id in driver_ids
