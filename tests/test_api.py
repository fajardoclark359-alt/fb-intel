"""
Live integration tests for FB-Intel backend.

These tests start the FastAPI app against a throwaway SQLite database and
exercise every major endpoint. Run with:

    pip install -r backend/requirements.txt
    pytest tests/test_api.py

or, from the backend directory:

    python -m pytest ../tests/test_api.py
"""

import os
import sys
import time
import threading
import subprocess
import time as _time

import pytest
from fastapi.testclient import TestClient

# Make the backend package importable when run from the repo root.
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "backend"))

from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------

def test_register_and_login(client):
    unique = f"test_{int(_time.time())}@example.com"
    reg = client.post("/auth/register", json={"email": unique, "password": "password123"})
    assert reg.status_code in (200, 201), reg.text

    login = client.post(
        "/auth/token",
        data={"username": unique, "password": "password123"},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert login.status_code == 200, login.text
    token = login.json()["access_token"]
    assert token

    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200, me.text
    assert me.json()["email"] == unique


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------

def test_health(client):
    res = client.get("/health")
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["status"] == "ok"
    assert body["service"] == "fb-intel"
    assert body["database"] == "connected"


# ---------------------------------------------------------------------------
# Pages + token status
# ---------------------------------------------------------------------------

def test_pages_crud_and_token_status(client):
    # register/login
    unique = f"test_{int(_time.time())}@example.com"
    client.post("/auth/register", json={"email": unique, "password": "password123"})
    login = client.post(
        "/auth/token",
        data={"username": unique, "password": "password123"},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # list (empty)
    res = client.get("/pages", headers=headers)
    assert res.status_code == 200
    assert res.json() == []

    # create
    payload = {
        "fb_page_id": "123456789",
        "page_name": "Test Page",
        "page_access_token": "fake_token_123",
        "token_expires_at": "2027-12-31T23:59:59Z",
    }
    res = client.post("/pages", json=payload, headers=headers)
    assert res.status_code in (200, 201), res.text
    page = res.json()
    page_id = page["id"]

    # list again (should have 1)
    res = client.get("/pages", headers=headers)
    assert res.status_code == 200
    assert len(res.json()) == 1

    # token status
    res = client.get(f"/pages/{page_id}/token-status", headers=headers)
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["page_id"] == page_id
    assert body["expired"] is False
    assert body["days_remaining"] is not None

    # delete
    res = client.delete(f"/pages/{page_id}", headers=headers)
    assert res.status_code == 200, res.text


# ---------------------------------------------------------------------------
# Dashboard stats
# ---------------------------------------------------------------------------

def test_dashboard_stats(client):
    unique = f"test_{int(_time.time())}@example.com"
    client.post("/auth/register", json={"email": unique, "password": "password123"})
    login = client.post(
        "/auth/token",
        data={"username": unique, "password": "password123"},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    res = client.get("/dashboard/stats", headers=headers)
    assert res.status_code == 200, res.text
    body = res.json()
    for key in ("total_posts", "total_pages", "avg_engagement", "posts_today",
                "sentiment_breakdown", "top_pages"):
        assert key in body, f"missing {key}"


# ---------------------------------------------------------------------------
# Search + boolean explain
# ---------------------------------------------------------------------------

def test_search_and_explain(client):
    unique = f"test_{int(_time.time())}@example.com"
    client.post("/auth/register", json={"email": unique, "password": "password123"})
    login = client.post(
        "/auth/token",
        data={"username": unique, "password": "password123"},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    res = client.get("/search", params={"q": "test", "limit": 5}, headers=headers)
    assert res.status_code == 200, res.text
    body = res.json()
    assert "total" in body and "results" in body

    res = client.get("/search/explain", params={"q": "launch OR release"}, headers=headers)
    assert res.status_code == 200, res.text
    assert "explanation" in res.json()


# ---------------------------------------------------------------------------
# Saved searches
# ---------------------------------------------------------------------------

def test_saved_searches(client):
    unique = f"test_{int(_time.time())}@example.com"
    client.post("/auth/register", json={"email": unique, "password": "password123"})
    login = client.post(
        "/auth/token",
        data={"username": unique, "password": "password123"},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    res = client.get("/saved-searches", headers=headers)
    assert res.status_code == 200
    assert res.json() == []

    res = client.post("/saved-searches",
                      json={"name": "test search", "query": "facebook"},
                      headers=headers)
    assert res.status_code in (200, 201), res.text
    search_id = res.json()["id"]

    res = client.get("/saved-searches", headers=headers)
    assert len(res.json()) == 1

    res = client.delete(f"/saved-searches/{search_id}", headers=headers)
    assert res.status_code == 200, res.text


# ---------------------------------------------------------------------------
# Webhooks
# ---------------------------------------------------------------------------

def test_webhooks(client):
    unique = f"test_{int(_time.time())}@example.com"
    client.post("/auth/register", json={"email": unique, "password": "password123"})
    login = client.post(
        "/auth/token",
        data={"username": unique, "password": "password123"},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    res = client.get("/webhooks", headers=headers)
    assert res.status_code == 200
    assert res.json() == []

    res = client.post("/webhooks",
                      json={"url": "https://example.com/webhook", "secret": "s3cr3t"},
                      headers=headers)
    assert res.status_code in (200, 201), res.text
    wh_id = res.json()["id"]

    res = client.delete(f"/webhooks/{wh_id}", headers=headers)
    assert res.status_code == 200, res.text
