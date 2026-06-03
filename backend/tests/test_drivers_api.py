from models.driver import Driver
from tests import auth_header, login_user


class TestDriversAPI:
    def test_admin_can_reactivate_soft_deleted_driver(self, client, db, seed_data):
        token = login_user(client, 'admin', 'Admin@2026!')
        driver_id = seed_data['driver'].driver_id

        deactivate = client.delete(
            f'/api/drivers/{driver_id}',
            headers=auth_header(token)
        )
        assert deactivate.status_code == 200

        db.session.expire_all()
        driver = db.session.get(Driver, driver_id)
        assert driver.is_active is False
        assert driver.status == 'inactive'

        activate = client.put(
            f'/api/drivers/{driver_id}',
            headers=auth_header(token),
            json={'is_active': True}
        )

        assert activate.status_code == 200
        db.session.expire_all()
        driver = db.session.get(Driver, driver_id)
        assert driver.is_active is True
        assert driver.status == 'available'

    def test_string_false_deactivates_driver(self, client, db, seed_data):
        token = login_user(client, 'admin', 'Admin@2026!')
        driver_id = seed_data['driver'].driver_id

        res = client.put(
            f'/api/drivers/{driver_id}',
            headers=auth_header(token),
            json={'is_active': 'false'}
        )

        assert res.status_code == 200
        db.session.expire_all()
        driver = db.session.get(Driver, driver_id)
        assert driver.is_active is False
        assert driver.status == 'inactive'
