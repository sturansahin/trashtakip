"""
Auth API Integration Tests
"""
from tests import login_user, auth_header


class TestAuthLogin:
    def test_login_success(self, client, seed_data):
        res = client.post('/api/auth/login', json={'username': 'admin', 'password': 'Admin@2026!'})
        data = res.get_json()
        assert res.status_code == 200
        assert data['success'] is True
        assert 'access_token' in data['data']
        assert 'refresh_token' in data['data']
        assert data['data']['user']['role'] == 'admin'

    def test_login_wrong_password(self, client, seed_data):
        res = client.post('/api/auth/login', json={'username': 'admin', 'password': 'WrongPass!'})
        assert res.status_code == 401
        assert res.get_json()['success'] is False

    def test_login_unknown_user(self, client, seed_data):
        res = client.post('/api/auth/login', json={'username': 'nonexistent', 'password': 'Pass@123!'})
        assert res.status_code == 401

    def test_login_missing_fields(self, client, seed_data):
        res = client.post('/api/auth/login', json={'username': 'admin'})
        assert res.status_code == 400

    def test_login_empty_body(self, client, seed_data):
        res = client.post('/api/auth/login', content_type='application/json')
        assert res.status_code == 400


class TestAuthRefresh:
    def test_refresh_token(self, client, seed_data):
        login_res = client.post('/api/auth/login', json={'username': 'admin', 'password': 'Admin@2026!'})
        refresh = login_res.get_json()['data']['refresh_token']
        res = client.post('/api/auth/refresh', json={'refresh_token': refresh})
        assert res.status_code == 200
        assert 'access_token' in res.get_json()['data']

    def test_refresh_invalid_token(self, client, seed_data):
        res = client.post('/api/auth/refresh', json={'refresh_token': 'invalid-token'})
        assert res.status_code == 401


class TestAuthLogout:
    def test_logout(self, client, seed_data):
        token = login_user(client, 'admin', 'Admin@2026!')
        res = client.post('/api/auth/logout', headers=auth_header(token))
        assert res.status_code == 200


class TestChangePassword:
    def test_change_password(self, client, seed_data):
        token = login_user(client, 'admin', 'Admin@2026!')
        res = client.post('/api/auth/change-password', headers=auth_header(token), json={
            'current_password': 'Admin@2026!',
            'new_password': 'NewPass@2026!',
            'confirm_password': 'NewPass@2026!'
        })
        assert res.status_code == 200

    def test_change_password_wrong_current(self, client, seed_data):
        token = login_user(client, 'admin', 'Admin@2026!')
        res = client.post('/api/auth/change-password', headers=auth_header(token), json={
            'current_password': 'WrongPass!',
            'new_password': 'NewPass@2026!',
            'confirm_password': 'NewPass@2026!'
        })
        assert res.status_code == 401
