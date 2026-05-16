"""
Truck API Integration Tests
"""
from tests import login_user, auth_header


class TestTruckCRUD:
    def test_get_trucks(self, client, seed_data):
        token = login_user(client, 'admin', 'Admin@2026!')
        res = client.get('/api/trucks', headers=auth_header(token))
        assert res.status_code == 200
        assert res.get_json()['success'] is True
        assert len(res.get_json()['data']['trucks']) >= 1

    def test_create_truck(self, client, seed_data):
        token = login_user(client, 'admin', 'Admin@2026!')
        res = client.post('/api/trucks', headers=auth_header(token), json={
            'plate': '34 NEW 001', 'model': 'New Truck', 'capacity': 10000
        })
        assert res.status_code == 201
        assert res.get_json()['success'] is True

    def test_create_duplicate_plate(self, client, seed_data):
        token = login_user(client, 'admin', 'Admin@2026!')
        res = client.post('/api/trucks', headers=auth_header(token), json={
            'plate': '34 TST 001', 'model': 'Dup', 'capacity': 5000
        })
        assert res.status_code == 409

    def test_update_truck(self, client, seed_data):
        token = login_user(client, 'admin', 'Admin@2026!')
        truck_id = seed_data['truck'].truck_id
        res = client.put(f'/api/trucks/{truck_id}', headers=auth_header(token), json={
            'status': 'active'
        })
        assert res.status_code == 200

    def test_viewer_cannot_create(self, client, seed_data):
        token = login_user(client, 'viewer1', 'View@2026!')
        res = client.post('/api/trucks', headers=auth_header(token), json={
            'plate': '34 VIW 001', 'model': 'X', 'capacity': 5000
        })
        assert res.status_code == 403

    def test_unauthenticated_request(self, client, seed_data):
        res = client.get('/api/trucks')
        assert res.status_code == 401
