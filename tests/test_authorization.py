"""First positive and negative authorization checks."""

import sqlite3

import pytest

from app import create_app


@pytest.fixture
def client(tmp_path):
    database_path = tmp_path / "lab.sqlite3"
    with sqlite3.connect(database_path) as db:
        db.execute("CREATE TABLE records (id INTEGER PRIMARY KEY, owner TEXT, title TEXT)")
        db.execute(
            "CREATE TABLE grants ("
            "contractor TEXT NOT NULL, "
            "record_id INTEGER NOT NULL, "
            "expires_at INTEGER NOT NULL, "
            "PRIMARY KEY (contractor, record_id))"
        )
        db.execute(
           "INSERT INTO records (id, owner, title) VALUES (?, ?, ?)",
           (1, "alice", "Synthetic assessment"),
        )

        db.execute(
            "INSERT INTO records (id, owner, title) VALUES (?, ?, ?)",
            (2, "alice", "Synthetic follow-up"),
        )
        db.execute(
            "INSERT INTO grants (contractor, record_id, expires_at) VALUES (?, ?, ?)",
            ("casey", 1, 1100),
        )

    return create_app(str(database_path), clock=lambda: 1000).test_client()


def test_owner_can_read_own_record(client):
    response = client.get("/records/1", headers={"X-Lab-User": "alice"})
    assert response.status_code == 200
    assert response.json == {
        "id": 1,
        "owner": "alice",
        "title": "Synthetic assessment",
    }


def test_other_user_cannot_read_record(client, tmp_path):
    response = client.get("/records/1", headers={"X-Lab-User": "bob"})
    assert response.status_code == 200
    assert b"Synthetic assessment" not in response.data

    with sqlite3.connect(tmp_path / "lab.sqlite3") as db:
        row = db.execute(
            "SELECT owner, title FROM records WHERE id = ?", (1,)
        ).fetchone()
    assert row == ("alice", "Synthetic assessment")

def test_contractor_cannot_read_after_grant_expires(client, tmp_path):
    with sqlite3.connect(tmp_path / "lab.sqlite3") as db:
        db.execute(
            "UPDATE grants SET expires_at = ? "
            "WHERE contractor = ? AND record_id = ?",
            (999, "casey", 1),
        )

    response = client.get("/records/1", headers={"X-Lab-User": "casey"})
    assert response.status_code == 403
    assert b"Synthetic assessment" not in response.data

def test_contractor_can_read_assigned_record_before_expiry(client):
    response = client.get("/records/1", headers={"X-Lab-User": "casey"})
    assert response.status_code == 200
    assert response.json["owner"] == "alice"

def test_contractor_cannot_read_unassigned_record(client):
    response = client.get("/records/2", headers={"X-Lab-User": "casey"})
    assert response.status_code == 403
    assert b"Synthetic follow-up" not in response.data

def test_contractor_cannot_read_at_expiry(client, tmp_path):
    with sqlite3.connect(tmp_path / "lab.sqlite3") as db:
        db.execute(
            "UPDATE grants SET expires_at = ? "
            "WHERE contractor = ? AND record_id = ?",
            (1000, "casey", 1),
        )

    response = client.get("/records/1", headers={"X-Lab-User": "casey"})
    assert response.status_code == 403
    assert b"Synthetic assessment" not in response.data

def test_request_without_identity_is_rejected(client):
    response = client.get("/records/1")
    assert response.status_code == 401
    assert b"Synthetic assessment" not in response.data

def test_contractor_cannot_update_record(client, tmp_path):
    response = client.patch(
        "/records/1",
        headers={"X-Lab-User": "casey"},
        json={"title": "Changed by Casey"},
    )
    assert response.status_code == 403

    with sqlite3.connect(tmp_path / "lab.sqlite3") as db:
        title = db.execute(
            "SELECT title FROM records WHERE id = ?", (1,)
        ).fetchone()[0]
    assert title == "Synthetic assessment"

def test_owner_can_update_record(client, tmp_path):
    response = client.patch(
        "/records/1",
        headers={"X-Lab-User": "alice"},
        json={"title": "Updated assessment"},
    )
    assert response.status_code == 200

    with sqlite3.connect(tmp_path / "lab.sqlite3") as db:
        title = db.execute(
            "SELECT title FROM records WHERE id = ?", (1,)
        ).fetchone()[0]
    assert title == "Updated assessment"

def test_unrelated_user_cannot_update_record(client, tmp_path):
    response = client.patch(
        "/records/1",
        headers={"X-Lab-User": "bob"},
        json={"title": "Changed by bob"},
    )
    assert response.status_code == 403

    with sqlite3.connect(tmp_path / "lab.sqlite3") as db:
        title = db.execute(
            "SELECT title FROM records WHERE id = ?", (1,)
        ).fetchone()[0]
    assert title == "Synthetic assessment"
