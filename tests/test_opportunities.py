"""
Tests for the Opportunity Management API (Task 2).
Run with:  pytest test/ -v
"""
import pytest
from skyfoundation import create_app
from skyfoundation.extensions import db as _db
from config.settings import TestingConfig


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


# ------------------------------------------------------------------ #
#  Helpers                                                             #
# ------------------------------------------------------------------ #

def register_and_login(client, email="opp@qf.org.qa", password="SecurePass1!"):
    client.post("/api/auth/signup", json={
        "full_name": "Opp Admin",
        "email": email,
        "password": password,
        "confirm_password": password,
    })
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    return res.get_json()["data"]["access_token"]


def auth_header(token):
    return {"Authorization": f"Bearer {token}"}


OPP_PAYLOAD = {
    "name": "Python Bootcamp",
    "duration": "3 Months",
    "start_date": "2026-06-01",
    "description": "Learn Python from scratch.",
    "skills": ["Python", "OOP", "Flask"],
    "category": "technology",
    "future_opportunities": "Backend developer, data scientist.",
    "max_applicants": 50,
}


# ------------------------------------------------------------------ #
#  US-2.1 / US-2.3  View all opportunities                            #
# ------------------------------------------------------------------ #

def test_list_empty(client):
    token = register_and_login(client, "list_empty@qf.org.qa")
    res = client.get("/api/opportunities", headers=auth_header(token))
    assert res.status_code == 200
    assert res.get_json()["data"]["opportunities"] == []


def test_list_requires_auth(client):
    res = client.get("/api/opportunities")
    assert res.status_code == 401


# ------------------------------------------------------------------ #
#  US-2.2  Add a new opportunity                                       #
# ------------------------------------------------------------------ #

def test_create_opportunity_success(client):
    token = register_and_login(client, "create_opp@qf.org.qa")
    res = client.post("/api/opportunities",
                      json=OPP_PAYLOAD,
                      headers=auth_header(token))
    assert res.status_code == 201
    data = res.get_json()["data"]["opportunity"]
    assert data["name"] == "Python Bootcamp"
    assert data["category"] == "technology"
    assert "Python" in data["skills"]
    assert data["max_applicants"] == 50


def test_create_opportunity_missing_required_fields(client):
    token = register_and_login(client, "miss_fields@qf.org.qa")
    res = client.post("/api/opportunities",
                      json={"name": "Incomplete"},
                      headers=auth_header(token))
    assert res.status_code == 422
    errors = res.get_json()["errors"]
    assert "duration" in errors
    assert "start_date" in errors
    assert "description" in errors


def test_create_opportunity_invalid_category(client):
    token = register_and_login(client, "bad_cat@qf.org.qa")
    payload = dict(OPP_PAYLOAD, category="invalid_category")
    res = client.post("/api/opportunities",
                      json=payload,
                      headers=auth_header(token))
    assert res.status_code == 422
    assert "category" in res.get_json()["errors"]


def test_create_opportunity_max_applicants_optional(client):
    token = register_and_login(client, "no_max@qf.org.qa")
    payload = dict(OPP_PAYLOAD)
    del payload["max_applicants"]
    res = client.post("/api/opportunities",
                      json=payload,
                      headers=auth_header(token))
    assert res.status_code == 201
    assert res.get_json()["data"]["opportunity"]["max_applicants"] is None


# ------------------------------------------------------------------ #
#  US-2.3  Opportunities isolated per admin                            #
# ------------------------------------------------------------------ #

def test_admin_isolation(client):
    token_a = register_and_login(client, "admin_a@qf.org.qa")
    token_b = register_and_login(client, "admin_b@qf.org.qa")

    # Admin A creates an opportunity
    client.post("/api/opportunities", json=OPP_PAYLOAD, headers=auth_header(token_a))

    # Admin B should see zero opportunities
    res = client.get("/api/opportunities", headers=auth_header(token_b))
    assert res.get_json()["data"]["opportunities"] == []


# ------------------------------------------------------------------ #
#  US-2.4  View opportunity details                                    #
# ------------------------------------------------------------------ #

def test_get_single_opportunity(client):
    token = register_and_login(client, "get_single@qf.org.qa")
    create_res = client.post("/api/opportunities",
                             json=OPP_PAYLOAD,
                             headers=auth_header(token))
    opp_id = create_res.get_json()["data"]["opportunity"]["id"]

    res = client.get(f"/api/opportunities/{opp_id}", headers=auth_header(token))
    assert res.status_code == 200
    assert res.get_json()["data"]["opportunity"]["id"] == opp_id


def test_get_other_admins_opportunity_returns_404(client):
    token_a = register_and_login(client, "owner_a@qf.org.qa")
    token_b = register_and_login(client, "stealer_b@qf.org.qa")

    create_res = client.post("/api/opportunities",
                             json=OPP_PAYLOAD,
                             headers=auth_header(token_a))
    opp_id = create_res.get_json()["data"]["opportunity"]["id"]

    res = client.get(f"/api/opportunities/{opp_id}", headers=auth_header(token_b))
    assert res.status_code == 404


# ------------------------------------------------------------------ #
#  US-2.5  Edit an opportunity                                         #
# ------------------------------------------------------------------ #

def test_update_opportunity(client):
    token = register_and_login(client, "updater@qf.org.qa")
    create_res = client.post("/api/opportunities",
                             json=OPP_PAYLOAD,
                             headers=auth_header(token))
    opp_id = create_res.get_json()["data"]["opportunity"]["id"]

    updated_payload = dict(OPP_PAYLOAD, name="Advanced Python Bootcamp", max_applicants=80)
    res = client.put(f"/api/opportunities/{opp_id}",
                     json=updated_payload,
                     headers=auth_header(token))
    assert res.status_code == 200
    data = res.get_json()["data"]["opportunity"]
    assert data["name"] == "Advanced Python Bootcamp"
    assert data["max_applicants"] == 80


def test_update_other_admins_opportunity_returns_404(client):
    token_a = register_and_login(client, "own_update_a@qf.org.qa")
    token_b = register_and_login(client, "bad_update_b@qf.org.qa")

    create_res = client.post("/api/opportunities",
                             json=OPP_PAYLOAD,
                             headers=auth_header(token_a))
    opp_id = create_res.get_json()["data"]["opportunity"]["id"]

    res = client.put(f"/api/opportunities/{opp_id}",
                     json=OPP_PAYLOAD,
                     headers=auth_header(token_b))
    assert res.status_code == 404


# ------------------------------------------------------------------ #
#  US-2.6  Delete an opportunity                                       #
# ------------------------------------------------------------------ #

def test_delete_opportunity(client):
    token = register_and_login(client, "deleter@qf.org.qa")
    create_res = client.post("/api/opportunities",
                             json=OPP_PAYLOAD,
                             headers=auth_header(token))
    opp_id = create_res.get_json()["data"]["opportunity"]["id"]

    del_res = client.delete(f"/api/opportunities/{opp_id}",
                            headers=auth_header(token))
    assert del_res.status_code == 200

    # Confirm it is gone
    get_res = client.get(f"/api/opportunities/{opp_id}",
                         headers=auth_header(token))
    assert get_res.status_code == 404


def test_delete_other_admins_opportunity_returns_404(client):
    token_a = register_and_login(client, "own_del_a@qf.org.qa")
    token_b = register_and_login(client, "bad_del_b@qf.org.qa")

    create_res = client.post("/api/opportunities",
                             json=OPP_PAYLOAD,
                             headers=auth_header(token_a))
    opp_id = create_res.get_json()["data"]["opportunity"]["id"]

    res = client.delete(f"/api/opportunities/{opp_id}",
                        headers=auth_header(token_b))
    assert res.status_code == 404


def test_list_shows_opportunity_after_create(client):
    token = register_and_login(client, "list_after@qf.org.qa")
    client.post("/api/opportunities", json=OPP_PAYLOAD, headers=auth_header(token))
    client.post("/api/opportunities", json=dict(OPP_PAYLOAD, name="Second Opp"), headers=auth_header(token))

    res = client.get("/api/opportunities", headers=auth_header(token))
    opps = res.get_json()["data"]["opportunities"]
    assert len(opps) == 2