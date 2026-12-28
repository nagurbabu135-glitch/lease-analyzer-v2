from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest

from app import users
from app.main import app

APP = str(Path(__file__).resolve().parents[2] / "frontend" / "streamlit_app.py")
PASSWORD = "long-test-password"


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    monkeypatch.setenv("APP_DB", str(tmp_path / "t.db"))
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    users.make_admin("boss@example.com", "Boss", PASSWORD)
    users.create_user("ann@example.com", "Ann", PASSWORD)


def test_roles_and_lockout():
    assert users.authenticate("boss@example.com", PASSWORD)["role"] == "admin"
    assert users.authenticate("ann@example.com", PASSWORD)["role"] == "user"
    for _ in range(5):
        with pytest.raises(ValueError):
            users.authenticate("ann@example.com", "wrong-password")
    with pytest.raises(ValueError):
        users.authenticate("ann@example.com", PASSWORD)


def test_reviews_are_private():
    client = TestClient(app)
    ann, boss = ("ann@example.com", PASSWORD), ("boss@example.com", PASSWORD)
    made = client.post("/api/analyses/text", json={"text": "An early termination fee applies here."}, auth=ann)
    assert made.status_code == 201
    assert client.get(f"/api/analyses/{made.json()['id']}", auth=ann).status_code == 200
    assert client.get(f"/api/analyses/{made.json()['id']}", auth=boss).status_code == 404
    assert client.get("/api/analyses/1").status_code == 401


def test_sign_in_and_review_in_ui():
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.text_input(key="si_email").set_value("ann@example.com")
    at.text_input(key="si_password").set_value(PASSWORD)
    at.button[0].click().run()
    assert not at.exception and "uid" in at.session_state
    at.text_area(key="paste").set_value("An early termination fee of $500 applies.")
    next(b for b in at.button if b.label == "Review contract").click().run()
    assert not at.exception
    assert users.list_users()[1]["reviews"] == 1
