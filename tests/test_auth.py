"""
Tests for the auth API.
Run with:  pytest tests/ -v
"""
import pytest
from skyfoundation import create_app
from skyfoundation.extensions import db as _db
from config import TestingConfig


@pytest.fixture(scope="session")
def app():
    application = create_app(TestingConfig)
    with application.app_context():
        _db.create_all()
        yield application
        _db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def db(app):
    yield _db
    _db.session.rollback()


# ------------------------------------------------------------------ #
#  Signup                                                              #
# ------------------------------------------------------------------ #

def test_signup_success(client):
    res = client.post("/api/auth/signup", json={
        "full_name": "Test Admin",
        "email": "test@qf.org.qa",
        "password": "SecurePass1!",
        "confirm_password": "SecurePass1!",
    })
    assert res.status_code == 201
    data = res.get_json()
    assert data["success"] is True
    assert data["data"]["admin"]["email"] == "test@qf.org.qa"


def test_signup_duplicate_email(client):
    payload = {
        "full_name": "Dup Admin",
        "email": "dup@qf.org.qa",
        "password": "SecurePass1!",
        "confirm_password": "SecurePass1!",
    }
    client.post("/api/auth/signup", json=payload)
    res = client.post("/api/auth/signup", json=payload)
    assert res.status_code == 409


def test_signup_missing_fields(client):
    res = client.post("/api/auth/signup", json={"email": "bad@x.com"})
    assert res.status_code == 422
    errors = res.get_json()["errors"]
    assert "full_name" in errors
    assert "password" in errors


def test_signup_short_password(client):
    res = client.post("/api/auth/signup", json={
        "full_name": "X",
        "email": "short@x.com",
        "password": "abc",
        "confirm_password": "abc",
    })
    assert res.status_code == 422
    assert "password" in res.get_json()["errors"]


def test_signup_password_mismatch(client):
    res = client.post("/api/auth/signup", json={
        "full_name": "X",
        "email": "mismatch@x.com",
        "password": "SecurePass1!",
        "confirm_password": "DifferentPass1!",
    })
    assert res.status_code == 422
    assert "confirm_password" in res.get_json()["errors"]


# ------------------------------------------------------------------ #
#  Login                                                               #
# ------------------------------------------------------------------ #

@pytest.fixture()
def registered_admin(client):
    client.post("/api/auth/signup", json={
        "full_name": "Login Admin",
        "email": "login@qf.org.qa",
        "password": "SecurePass1!",
        "confirm_password": "SecurePass1!",
    })
    return {"email": "login@qf.org.qa", "password": "SecurePass1!"}


def test_login_success(client, registered_admin):
    res = client.post("/api/auth/login", json={
        "email": registered_admin["email"],
        "password": registered_admin["password"],
    })
    assert res.status_code == 200
    data = res.get_json()
    assert data["success"] is True
    assert "access_token" in data["data"]


def test_login_wrong_password(client, registered_admin):
    res = client.post("/api/auth/login", json={
        "email": registered_admin["email"],
        "password": "WrongPassword!",
    })
    assert res.status_code == 401
    assert res.get_json()["success"] is False


def test_login_unknown_email(client):
    res = client.post("/api/auth/login", json={
        "email": "nobody@x.com",
        "password": "SomePassword1!",
    })
    assert res.status_code == 401


def test_login_missing_fields(client):
    res = client.post("/api/auth/login", json={})
    assert res.status_code == 422


# ------------------------------------------------------------------ #
#  Forgot password                                                     #
# ------------------------------------------------------------------ #

def test_forgot_password_registered_email(client, registered_admin):
    res = client.post("/api/auth/forgot-password", json={"email": registered_admin["email"]})
    assert res.status_code == 200
    assert res.get_json()["success"] is True


def test_forgot_password_unregistered_email(client):
    # Should still return 200 (privacy protection)
    res = client.post("/api/auth/forgot-password", json={"email": "ghost@x.com"})
    assert res.status_code == 200
    assert res.get_json()["success"] is True


def test_forgot_password_invalid_email(client):
    res = client.post("/api/auth/forgot-password", json={"email": "not-an-email"})
    assert res.status_code == 422


# ------------------------------------------------------------------ #
#  Protected endpoint                                                  #
# ------------------------------------------------------------------ #

def test_me_without_token(client):
    res = client.get("/api/auth/me")
    assert res.status_code == 401


def test_me_with_token(client, registered_admin):
    login_res = client.post("/api/auth/login", json={
        "email": registered_admin["email"],
        "password": registered_admin["password"],
    })
    token = login_res.get_json()["data"]["access_token"]
    res = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    assert res.get_json()["data"]["admin"]["email"] == registered_admin["email"]