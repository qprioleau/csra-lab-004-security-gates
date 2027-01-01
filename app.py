"""Synthetic authorization lab application."""

import sqlite3
from time import time
from flask import Flask, abort, jsonify, request


def create_app(database_path: str, clock=time) -> Flask:
    app = Flask(__name__)

    @app.get("/records/<int:record_id>")
    def get_record(record_id: int):
        # The header stands in for an authenticated identity in this isolated lab.
        username = request.headers.get("X-Lab-User")
        if not username:
            abort(401)

        with sqlite3.connect(database_path) as db:
            row = db.execute(
                "SELECT id, owner, title FROM records WHERE id = ?", (record_id,)
            ).fetchone()

        if row is None:
            abort(404)
        if row[1] != username:  # Nonowners need a current grant.
            with sqlite3.connect(database_path) as db:
                grant = db.execute(
                    "SELECT expires_at FROM grants "
                    "WHERE contractor = ? AND record_id = ?",
                    (username, record_id),
                ).fetchone()

            if grant is None or grant[0] <= clock():
                abort(403)
        return jsonify({"id": row[0], "owner": row[1], "title": row[2]})

    @app.patch("/records/<int:record_id>")
    def update_record(record_id: int):
        username = request.headers.get("X-Lab-User")
        if not username:
            abort(401)

        data = request.get_json(silent=True)
        if not isinstance(data, dict) or not isinstance(data.get("title"), str):
            abort(400)

        with sqlite3.connect(database_path) as db:
            row = db.execute(
                "SELECT owner FROM records WHERE id = ?", (record_id,)
            ).fetchone()
            if row is None:
                abort(404)
            if row[0] != username:
                abort(403)

            db.execute(
                "UPDATE records SET title = ? WHERE id = ?",
                (data["title"], record_id),
            )

        return jsonify({"id": record_id, "title": data["title"]})

    return app
