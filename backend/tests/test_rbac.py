"""
RBAC Tests – Her rol için erişim kontrolü
"""
from tests import login_user, auth_header


class TestRBAC:
    """Rol bazlı erişim kontrolü testleri."""

    def test_admin_access_users(self, client, seed_data):
        token = login_user(client, 'admin', 'Admin@2026!')
        res = client.get('/api/users', headers=auth_header(token))
        assert res.status_code == 200

    def test_operator_cannot_access_users(self, client, seed_data):
        token = login_user(client, 'operator1', 'Ops@2026!')
        res = client.get('/api/users', headers=auth_header(token))
        assert res.status_code == 403

    def test_driver_cannot_access_users(self, client, seed_data):
        token = login_user(client, 'driver1', 'Driver@2026!')
        res = client.get('/api/users', headers=auth_header(token))
        assert res.status_code == 403

    def test_viewer_cannot_create_truck(self, client, seed_data):
        token = login_user(client, 'viewer1', 'View@2026!')
        res = client.post('/api/trucks', headers=auth_header(token), json={
            'plate': '34 V 001', 'model': 'X', 'capacity': 5000
        })
        assert res.status_code == 403

    def test_viewer_can_read_trucks(self, client, seed_data):
        token = login_user(client, 'viewer1', 'View@2026!')
        res = client.get('/api/trucks', headers=auth_header(token))
        assert res.status_code == 200

    def test_operator_can_create_truck(self, client, seed_data):
        token = login_user(client, 'operator1', 'Ops@2026!')
        res = client.post('/api/trucks', headers=auth_header(token), json={
            'plate': '34 OPS 001', 'model': 'OP Truck', 'capacity': 8000
        })
        assert res.status_code == 201

    def test_driver_sees_own_assignments(self, client, seed_data):
        token = login_user(client, 'driver1', 'Driver@2026!')
        res = client.get('/api/assignments', headers=auth_header(token))
        assert res.status_code == 200

    def test_health_no_auth_required(self, client, seed_data):
        res = client.get('/api/health')
        # Health endpoint auth gerektirmemeli – 200 veya 503
        assert res.status_code in (200, 503)
