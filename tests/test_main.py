
# tests/test_main.py
# Purpose: Automatically test FastAPI endpoints using an isolated SQLite database.

import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.main import app
from backend.database import Base, get_db


# Create a separate SQLite database for testing.
test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=test_engine
)


# Override FastAPI's database dependency.
def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)


# Reset test database before every test.
@pytest.fixture(autouse=True)
def reset_test_database():
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    yield


# Test 1: Health endpoint.
def test_health():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


# Test 2: Create a customer.
def test_create_customer():
    customer_data = {
        "name": "Test Customer",
        "email": "test@example.com",
        "mobile": "9876543210"
    }

    response = client.post("/customers", json=customer_data)

    assert response.status_code == 200
    assert response.json()["name"] == "Test Customer"
    assert response.json()["email"] == "test@example.com"


# Test 3: Retrieve customers.
def test_get_customers():
    customer_data = {
        "name": "Ravi",
        "email": "ravi@example.com",
        "mobile": "9876543210"
    }

    client.post("/customers", json=customer_data)

    response = client.get("/customers")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["name"] == "Ravi"


# Test 4: Delete an existing customer.
def test_delete_customer():
    customer_data = {
        "name": "Priya",
        "email": "priya@example.com",
        "mobile": "9876543210"
    }

    create_response = client.post(
        "/customers",
        json=customer_data
    )

    customer_id = create_response.json()["id"]

    delete_response = client.delete(
        f"/customers/{customer_id}"
    )

    assert delete_response.status_code == 200
    assert delete_response.json() == {
        "message": "Customer deleted successfully"
    }

    get_response = client.get("/customers")

    assert get_response.status_code == 200
    assert len(get_response.json()) == 0


# Test 5: Delete a customer that does not exist.
def test_delete_customer_not_found():
    response = client.delete("/customers/999999")

    assert response.status_code == 404
    assert response.json() == {
        "detail": "Customer not found"
    }
# Test 6: Reject invalid customer data.
def test_create_customer_invalid_data():
    customer_data = {
        "name": "A",              # Too short
        "email": "test@example.com",
        "mobile": "123"           # Too short
    }

    response = client.post("/customers", json=customer_data)

    assert response.status_code == 422