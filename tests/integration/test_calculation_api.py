from uuid import UUID, uuid4

import pytest
import requests

from app.models.calculation import Calculation


@pytest.fixture
def base_url(fastapi_server: str) -> str:
    return fastapi_server.rstrip("/")


def make_user(base_url: str) -> dict:
    suffix = uuid4().hex[:10]
    payload = {
        "first_name": "Bread",
        "last_name": "Tester",
        "email": f"bread_{suffix}@example.com",
        "username": f"bread_{suffix}",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!",
    }
    r = requests.post(f"{base_url}/auth/register", json=payload)
    assert r.status_code == 201, r.text
    r = requests.post(f"{base_url}/auth/login",
                      json={"username": payload["username"], "password": payload["password"]})
    assert r.status_code == 200, r.text
    body = r.json()
    return {"user_id": body["user_id"],
            "headers": {"Authorization": f"Bearer {body['access_token']}"}}


def create(base_url, user, calc_type="addition", inputs=(10, 5), **extra):
    return requests.post(f"{base_url}/calculations",
                         json={"type": calc_type, "inputs": list(inputs), **extra},
                         headers=user["headers"])


# ---------------------------------------------------------------------------
# Add
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("calc_type, inputs, expected", [
    ("addition", [10, 5], 15),
    ("subtraction", [10, 3, 2], 5),
    ("multiplication", [2, 3, 4], 24),
    ("division", [100, 2, 5], 10),
    ("ADDITION", [1, 2], 3),
])
def test_add_computes_result(base_url, calc_type, inputs, expected):
    user = make_user(base_url)
    r = create(base_url, user, calc_type, inputs)
    assert r.status_code == 201, r.text
    assert r.json()["result"] == expected
    assert r.json()["type"] == calc_type.lower()


def test_add_saves_row_for_token_owner(base_url, db_session):
    user = make_user(base_url)
    r = create(base_url, user, user_id=str(uuid4()))      # client-supplied owner is ignored
    created = r.json()
    assert created["user_id"] == user["user_id"]

    row = db_session.query(Calculation).filter(Calculation.id == UUID(created["id"])).first()
    assert row is not None
    assert row.inputs == [10, 5]
    assert row.result == 15
    assert str(row.user_id) == user["user_id"]


# ---------------------------------------------------------------------------
# Browse / Read
# ---------------------------------------------------------------------------
def test_browse_empty(base_url):
    user = make_user(base_url)
    r = requests.get(f"{base_url}/calculations", headers=user["headers"])
    assert r.status_code == 200 and r.json() == []


def test_browse_returns_only_own_calculations(base_url):
    a, b = make_user(base_url), make_user(base_url)
    a1 = create(base_url, a).json()["id"]
    a2 = create(base_url, a, "multiplication", (2, 3)).json()["id"]
    b1 = create(base_url, b).json()["id"]

    ids_a = {c["id"] for c in requests.get(f"{base_url}/calculations", headers=a["headers"]).json()}
    ids_b = {c["id"] for c in requests.get(f"{base_url}/calculations", headers=b["headers"]).json()}
    assert ids_a == {a1, a2}
    assert ids_b == {b1}


def test_read_calculation(base_url):
    user = make_user(base_url)
    created = create(base_url, user, "multiplication", (3, 4)).json()
    r = requests.get(f"{base_url}/calculations/{created['id']}", headers=user["headers"])
    assert r.status_code == 200
    assert r.json()["inputs"] == [3, 4] and r.json()["result"] == 12


def test_read_nonexistent_returns_404(base_url):
    user = make_user(base_url)
    r = requests.get(f"{base_url}/calculations/{uuid4()}", headers=user["headers"])
    assert r.status_code == 404


def test_read_invalid_id_returns_400(base_url):
    user = make_user(base_url)
    r = requests.get(f"{base_url}/calculations/not-a-uuid", headers=user["headers"])
    assert r.status_code == 400


# ---------------------------------------------------------------------------
# Edit
# ---------------------------------------------------------------------------
def test_edit_recomputes_and_persists(base_url, db_session):
    user = make_user(base_url)
    calc_id = create(base_url, user, "multiplication", (3, 4)).json()["id"]

    r = requests.put(f"{base_url}/calculations/{calc_id}",
                     json={"inputs": [5, 6]}, headers=user["headers"])
    assert r.status_code == 200, r.text
    assert r.json()["result"] == 30

    row = db_session.query(Calculation).filter(Calculation.id == UUID(calc_id)).first()
    assert row.inputs == [5, 6] and row.result == 30


def test_edit_to_division_by_zero_is_rejected_and_unchanged(base_url):
    user = make_user(base_url)
    calc_id = create(base_url, user, "division", (10, 5)).json()["id"]

    r = requests.put(f"{base_url}/calculations/{calc_id}",
                     json={"inputs": [5, 0]}, headers=user["headers"])
    assert r.status_code == 400

    current = requests.get(f"{base_url}/calculations/{calc_id}", headers=user["headers"]).json()
    assert current["inputs"] == [10, 5] and current["result"] == 2


def test_edit_with_one_input_returns_422(base_url):
    user = make_user(base_url)
    calc_id = create(base_url, user).json()["id"]
    r = requests.put(f"{base_url}/calculations/{calc_id}",
                     json={"inputs": [1]}, headers=user["headers"])
    assert r.status_code == 422


def test_edit_nonexistent_returns_404(base_url):
    user = make_user(base_url)
    r = requests.put(f"{base_url}/calculations/{uuid4()}",
                     json={"inputs": [1, 2]}, headers=user["headers"])
    assert r.status_code == 404


# ---------------------------------------------------------------------------
# Delete
# ---------------------------------------------------------------------------
def test_delete_removes_only_that_calculation(base_url, db_session):
    user = make_user(base_url)
    keep = create(base_url, user, "addition", (1, 2)).json()["id"]
    drop = create(base_url, user, "addition", (3, 4)).json()["id"]

    assert requests.delete(f"{base_url}/calculations/{drop}", headers=user["headers"]).status_code == 204
    assert requests.get(f"{base_url}/calculations/{drop}", headers=user["headers"]).status_code == 404
    assert requests.get(f"{base_url}/calculations/{keep}", headers=user["headers"]).status_code == 200

    assert db_session.query(Calculation).filter(Calculation.id == UUID(drop)).first() is None


def test_delete_nonexistent_returns_404(base_url):
    user = make_user(base_url)
    r = requests.delete(f"{base_url}/calculations/{uuid4()}", headers=user["headers"])
    assert r.status_code == 404


# ---------------------------------------------------------------------------
# Unauthorized access
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("method, path, body", [
    ("get", "/calculations", None),
    ("post", "/calculations", {"type": "addition", "inputs": [1, 2]}),
    ("get", f"/calculations/{uuid4()}", None),
    ("put", f"/calculations/{uuid4()}", {"inputs": [1, 2]}),
    ("delete", f"/calculations/{uuid4()}", None),
])
def test_requests_without_a_token_get_401(base_url, method, path, body):
    r = requests.request(method, f"{base_url}{path}", json=body)
    assert r.status_code == 401


def test_request_with_a_bad_token_gets_401(base_url):
    r = requests.get(f"{base_url}/calculations", headers={"Authorization": "Bearer not.a.real.token"})
    assert r.status_code == 401


def test_other_users_cannot_read_edit_or_delete_my_calculation(base_url):
    owner, other = make_user(base_url), make_user(base_url)
    calc_id = create(base_url, owner).json()["id"]
    url = f"{base_url}/calculations/{calc_id}"

    assert requests.get(url, headers=other["headers"]).status_code == 404
    assert requests.put(url, json={"inputs": [1, 2]}, headers=other["headers"]).status_code == 404
    assert requests.delete(url, headers=other["headers"]).status_code == 404

    still_there = requests.get(url, headers=owner["headers"])
    assert still_there.status_code == 200 and still_there.json()["inputs"] == [10, 5]


# ---------------------------------------------------------------------------
# The server rejects input the browser would normally block
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("body", [
    pytest.param({"type": "power", "inputs": [2, 3]}, id="unknown-type"),
    pytest.param({"type": "addition", "inputs": [5]}, id="single-input"),
    pytest.param({"type": "addition", "inputs": []}, id="empty-inputs"),
    pytest.param({"type": "addition", "inputs": "5, 6"}, id="inputs-not-a-list"),
    pytest.param({"type": "addition", "inputs": [5, "abc"]}, id="non-numeric-input"),
    pytest.param({"type": "division", "inputs": [10, 0]}, id="divide-by-zero"),
    pytest.param({"type": "division", "inputs": [10, 2, 0]}, id="divide-by-zero-later"),
    pytest.param({"inputs": [1, 2]}, id="missing-type"),
    pytest.param({"type": "addition"}, id="missing-inputs"),
])
def test_server_rejects_input_the_browser_blocks(base_url, body):
    user = make_user(base_url)
    r = requests.post(f"{base_url}/calculations", json=body, headers=user["headers"])
    assert r.status_code == 422
    assert requests.get(f"{base_url}/calculations", headers=user["headers"]).json() == []