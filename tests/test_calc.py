from fastapi.testclient import TestClient
from app.main import app
import json

client = TestClient(app)

def test_calculate_settlement():
    response = client.post("/calculate/settlement", json={"load": 100, "youngs_modulus": 2000})
    assert response.status_code == 200
    assert response.json() == {"settlement": 0.05}

def test_calculate_settlement_zero_modulus():
    response = client.post("/calculate/settlement", json={"load": 100, "youngs_modulus": 0})
    # When the service returns float('inf'), the default JSON serializer in FastAPI/Starlette
    # will fail because 'inf' is not a valid JSON value. This results in an
    # internal server error (status code 500).
    assert response.status_code == 500
    assert "ValueError: Out of range float values are not JSON compliant: inf" in response.text

def test_calculate_bearing_capacity_exact():
    # Test with a friction angle that is in the table
    response = client.post(
        "/calculate/bearing_capacity",
        json={
            "friction_angle": 30,
            "unit_weight": 18,
            "footing_depth": 1,
            "footing_width": 2,
        },
    )
    assert response.status_code == 200
    # q_ult = 18 * 1 * 22.5 + 0.5 * 18 * 2 * 19.7 = 405 + 354.6 = 759.6
    assert abs(response.json()["ultimate_bearing_capacity"] - 759.6) < 0.01

def test_calculate_bearing_capacity_interpolated():
    # Test with a friction angle that needs interpolation
    response = client.post(
        "/calculate/bearing_capacity",
        json={
            "friction_angle": 28,
            "unit_weight": 20,
            "footing_depth": 1.5,
            "footing_width": 2.5,
        },
    )
    assert response.status_code == 200
    # For phi=25: Nq=12.7, Nr=9.7
    # For phi=30: Nq=22.5, Nr=19.7
    # Interpolating for phi=28:
    # Nq = 12.7 + (28-25) * (22.5-12.7)/(30-25) = 12.7 + 3 * 9.8/5 = 12.7 + 5.88 = 18.58
    # Nr = 9.7 + (28-25) * (19.7-9.7)/(30-25) = 9.7 + 3 * 10/5 = 9.7 + 6 = 15.7
    # q_ult = 20 * 1.5 * 18.58 + 0.5 * 20 * 2.5 * 15.7 = 557.4 + 392.5 = 949.9
    assert abs(response.json()["ultimate_bearing_capacity"] - 949.9) < 0.01

