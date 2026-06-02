"""
GPS route simulation tests.
"""
from routes.gps_routes import _service_route_coordinates


class TestGPSRoutePlanning:
    def test_service_route_coordinates_avoid_shared_depot_legs(self):
        depot = [36.918016, 34.895917]
        coords = [
            depot,
            [36.919000, 34.897000],
            [36.923000, 34.905000],
            [36.930000, 34.920000],
            [36.936000, 34.935000],
            [36.930000, 34.920000],
            [36.923000, 34.905000],
            [36.919000, 34.897000],
            depot
        ]

        service_coords = _service_route_coordinates(coords)

        assert len(service_coords) >= 2
        assert service_coords[0] != depot
        assert service_coords[-1] != depot
        assert [36.936000, 34.935000] in service_coords
