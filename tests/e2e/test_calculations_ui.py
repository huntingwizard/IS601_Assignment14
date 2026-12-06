from uuid import uuid4

import pytest
import requests
from playwright.sync_api import expect


@pytest.fixture
def base_url(fastapi_server: str) -> str:
    return fastapi_server.rstrip("/")


def new_user(base_url: str) -> dict:
    """Register and log in a fresh user through the API."""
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
    data = r.json()
    return {
        "username": payload["username"],
        "token": data["access_token"],
        "refresh": data["refresh_token"],
        "headers": {"Authorization": f"Bearer {data['access_token']}"},
    }


def api_create(base_url, user, calc_type="addition", inputs=(10, 5)):
    r = requests.post(f"{base_url}/calculations",
                      json={"type": calc_type, "inputs": list(inputs)}, headers=user["headers"])
    assert r.status_code == 201, r.text
    return r.json()


def api_list(base_url, user):
    r = requests.get(f"{base_url}/calculations", headers=user["headers"])
    assert r.status_code == 200, r.text
    return r.json()


def sign_in(page, base_url, user):
    """Store the user's tokens in localStorage, as the login page would."""
    page.goto(f"{base_url}/login")
    page.evaluate(
        """([token, refresh, username]) => {
            localStorage.setItem('access_token', token);
            localStorage.setItem('refresh_token', refresh);
            localStorage.setItem('username', username);
        }""",
        [user["token"], user["refresh"], user["username"]],
    )


@pytest.fixture
def user(base_url):
    return new_user(base_url)


@pytest.fixture
def signed_in_page(page, base_url, user):
    sign_in(page, base_url, user)
    page.on("dialog", lambda dialog: dialog.accept())     # the app uses confirm() before deleting
    return page


def add_via_form(page, calc_type: str, inputs_text: str):
    page.select_option("#calcType", calc_type)
    page.fill("#calcInputs", inputs_text)
    page.click('#calculationForm button[type="submit"]')


# ---------------------------------------------------------------------------
# Add
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("calc_type, inputs, expected", [
    ("addition", "10, 5", "15"),
    ("subtraction", "10, 3, 2", "5"),
    ("multiplication", "2, 3, 4", "24"),
    ("division", "100, 2, 5", "10"),
])
def test_add_calculation(signed_in_page, base_url, user, calc_type, inputs, expected):
    page = signed_in_page
    page.goto(f"{base_url}/dashboard")
    add_via_form(page, calc_type, inputs)

    expect(page.locator("#successMessage")).to_have_text(f"Calculation complete: {expected}")
    rows = page.locator("#calculationsTable tr:has(.delete-calc)")
    expect(rows).to_have_count(1)
    expect(rows.first).to_contain_text(calc_type)

    saved = api_list(base_url, user)
    assert len(saved) == 1
    assert saved[0]["type"] == calc_type and saved[0]["result"] == float(expected)


# ---------------------------------------------------------------------------
# Browse
# ---------------------------------------------------------------------------
def test_browse_shows_only_my_calculations(signed_in_page, base_url, user):
    other = new_user(base_url)
    api_create(base_url, user, "addition", (1, 2))
    api_create(base_url, user, "multiplication", (2, 3))
    api_create(base_url, other, "subtraction", (9, 4))

    page = signed_in_page
    page.goto(f"{base_url}/dashboard")
    expect(page.locator("#calculationsTable tr:has(.delete-calc)")).to_have_count(2)
    table = page.locator("#calculationsTable")
    expect(table).to_contain_text("multiplication")
    expect(table).not_to_contain_text("subtraction")


def test_browse_empty_state(signed_in_page, base_url):
    signed_in_page.goto(f"{base_url}/dashboard")
    expect(signed_in_page.locator("#calculationsTable")).to_contain_text("No calculations found")


# ---------------------------------------------------------------------------
# Read
# ---------------------------------------------------------------------------
def test_read_calculation_details(signed_in_page, base_url, user):
    calc = api_create(base_url, user, "multiplication", (3, 4))
    calc_id = calc["id"]

    page = signed_in_page
    page.goto(f"{base_url}/dashboard")
    page.click(f'a[href="/dashboard/view/{calc_id}"]')

    expect(page).to_have_url(f"{base_url}/dashboard/view/{calc_id}")
    details = page.locator("#calcDetails")
    expect(details).to_contain_text("12")
    expect(details).to_contain_text("multiplication")
    expect(details).to_contain_text("3, 4")
    expect(details).to_contain_text(calc_id)


# ---------------------------------------------------------------------------
# Edit
# ---------------------------------------------------------------------------
def test_edit_calculation_updates_result(signed_in_page, base_url, user):
    calc = api_create(base_url, user, "multiplication", (3, 4))
    calc_id = calc["id"]

    page = signed_in_page
    page.goto(f"{base_url}/dashboard")
    page.click(f'a[href="/dashboard/edit/{calc_id}"]')

    expect(page.locator("#calcType")).to_have_value("multiplication")
    expect(page.locator("#calcInputs")).to_have_value("3, 4")

    page.fill("#calcInputs", "5, 6")
    expect(page.locator("#previewResult")).to_contain_text("30")
    page.click('#editCalculationForm button[type="submit"]')

    page.wait_for_url(f"{base_url}/dashboard/view/{calc_id}")      # redirects after saving
    expect(page.locator("#calcDetails")).to_contain_text("30")

    stored = requests.get(f"{base_url}/calculations/{calc_id}", headers=user["headers"]).json()
    assert stored["inputs"] == [5, 6] and stored["result"] == 30


# ---------------------------------------------------------------------------
# Delete
# ---------------------------------------------------------------------------
def test_delete_calculation_from_dashboard(signed_in_page, base_url, user):
    api_create(base_url, user)

    page = signed_in_page
    page.goto(f"{base_url}/dashboard")
    page.click(".delete-calc")

    expect(page.locator("#successMessage")).to_have_text("Calculation deleted successfully")
    expect(page.locator("#calculationsTable .delete-calc")).to_have_count(0)
    assert api_list(base_url, user) == []


def test_delete_calculation_from_view_page(signed_in_page, base_url, user):
    calc = api_create(base_url, user)
    calc_id = calc["id"]

    page = signed_in_page
    page.goto(f"{base_url}/dashboard/view/{calc_id}")
    expect(page.locator("#calcDetails")).to_contain_text("15")      # wait for the page to load
    page.click("#deleteBtn")

    page.wait_for_url(f"{base_url}/dashboard")                      # redirects after deleting
    expect(page.locator("#calculationsTable")).to_contain_text("No calculations found")
    assert requests.get(f"{base_url}/calculations/{calc_id}", headers=user["headers"]).status_code == 404


# ---------------------------------------------------------------------------
# Negative: client-side validation blocks bad input
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("calc_type, inputs, message", [
    ("addition", "5", "at least two numbers"),
    ("addition", "5, abc", "not a valid number"),
    ("addition", "5,, 7", "at least two numbers"),
    ("division", "10, 0", "Division by zero"),
])
def test_form_blocks_invalid_input(signed_in_page, base_url, user, calc_type, inputs, message):
    page = signed_in_page
    page.goto(f"{base_url}/dashboard")
    add_via_form(page, calc_type, inputs)

    expect(page.locator("#errorMessage")).to_contain_text(message)
    assert api_list(base_url, user) == []          # nothing reached the server


# ---------------------------------------------------------------------------
# Negative: the server still rejects what the browser would block
# ---------------------------------------------------------------------------
def test_server_rejects_operation_the_form_does_not_offer(signed_in_page, base_url, user):
    page = signed_in_page
    page.goto(f"{base_url}/dashboard")
    # Tamper with the page: add an operation the dropdown never offers.
    page.evaluate("document.getElementById('calcType').add(new Option('Power', 'power'))")
    add_via_form(page, "power", "2, 3")

    expect(page.locator("#errorMessage")).to_contain_text("Type must be one of")
    assert api_list(base_url, user) == []


# ---------------------------------------------------------------------------
# Negative: unauthorized access
# ---------------------------------------------------------------------------
def test_dashboard_requires_login(page, base_url):
    page.goto(f"{base_url}/dashboard")
    page.wait_for_url(f"{base_url}/login")


def test_invalid_token_sends_user_back_to_login(page, base_url):
    page.goto(f"{base_url}/login")
    page.evaluate("""() => {
        localStorage.setItem('access_token', 'not.a.real.token');
        localStorage.setItem('username', 'ghost');
    }""")
    page.goto(f"{base_url}/dashboard")
    page.wait_for_url(f"{base_url}/login")
    assert page.evaluate("localStorage.getItem('access_token')") is None


@pytest.mark.parametrize("path", ["view", "edit"])
def test_cannot_open_another_users_calculation(signed_in_page, base_url, path):
    owner = new_user(base_url)
    calc = api_create(base_url, owner)

    signed_in_page.goto(f"{base_url}/dashboard/{path}/{calc['id']}")
    error_state = signed_in_page.locator("#errorState")
    expect(error_state).to_be_visible()
    expect(error_state).to_contain_text("Calculation Not Found")


@pytest.mark.parametrize("calc_id", [str(uuid4()), "not-a-uuid"], ids=["unknown-id", "malformed-id"])
def test_view_page_handles_missing_or_malformed_id(signed_in_page, base_url, calc_id):
    signed_in_page.goto(f"{base_url}/dashboard/view/{calc_id}")
    expect(signed_in_page.locator("#errorState")).to_be_visible()