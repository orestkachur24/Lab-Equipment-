"""Small standard-library implementation of the equipment-loan use case."""

from __future__ import annotations

import json
import os
import re
import sqlite3
from datetime import date
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse


TRANSITIONS = {
    ("Requested", "approve"): "Approved",
    ("Requested", "reject"): "Rejected",
    ("Requested", "cancel"): "Cancelled",
    ("Approved", "cancel"): "Cancelled",
    ("Approved", "issue"): "Issued",
    ("Issued", "return"): "Returned",
}
ACTIVE_STATUSES = ("Requested", "Approved", "Issued")


class LoanError(Exception):
    def __init__(self, message: str, status: int = 409):
        super().__init__(message)
        self.status = status


def _next_status(current: str, event: str) -> str:
    """The one place where loan-request state transitions are decided."""
    target = TRANSITIONS.get((current, event))
    if target is None:
        if (current, event) in {("Approved", "approve"), ("Issued", "issue")}:
            return current
        raise LoanError("Event is not allowed in the current state", 409)
    return target


def initialize_database(connection: sqlite3.Connection, seed: bool = False) -> None:
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS students (
            student_id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            group_name TEXT NOT NULL,
            eligible INTEGER NOT NULL CHECK (eligible IN (0, 1))
        );
        CREATE TABLE IF NOT EXISTS lab_assistants (
            lab_assistant_id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE
        );
        CREATE TABLE IF NOT EXISTS equipment_categories (
            category_id INTEGER PRIMARY KEY,
            name TEXT NOT NULL UNIQUE
        );
        CREATE TABLE IF NOT EXISTS equipment_items (
            item_id INTEGER PRIMARY KEY,
            lab_assistant_id INTEGER NOT NULL REFERENCES lab_assistants(lab_assistant_id),
            category_id INTEGER NOT NULL REFERENCES equipment_categories(category_id),
            name TEXT NOT NULL,
            description TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS loan_requests (
            request_id INTEGER PRIMARY KEY,
            student_id INTEGER NOT NULL REFERENCES students(student_id),
            item_id INTEGER NOT NULL REFERENCES equipment_items(item_id),
            submitted_at TEXT NOT NULL,
            requested_from TEXT NOT NULL,
            requested_until TEXT NOT NULL,
            purpose TEXT NOT NULL,
            status TEXT NOT NULL CHECK (status IN
                ('Requested', 'Approved', 'Rejected', 'Issued', 'Returned', 'Cancelled')),
            CHECK (requested_until > requested_from)
        );
        CREATE UNIQUE INDEX IF NOT EXISTS one_active_request_per_student_item
            ON loan_requests(student_id, item_id)
            WHERE status IN ('Requested', 'Approved', 'Issued');
        CREATE TABLE IF NOT EXISTS outbox (
            id INTEGER PRIMARY KEY,
            recipient TEXT NOT NULL,
            subject TEXT NOT NULL,
            created_at TEXT NOT NULL,
            sent_at TEXT
        );
        """
    )
    if seed:
        connection.execute(
            "INSERT OR IGNORE INTO students(student_id, name, email, group_name, eligible) "
            "VALUES (1, 'Demo Student', 'student@university.example', 'DEMO', 1)"
        )
        connection.execute(
            "INSERT OR IGNORE INTO lab_assistants(lab_assistant_id, name, email) "
            "VALUES (1, 'Demo Lab Assistant', 'lab-assistant@university.example')"
        )
        connection.execute(
            "INSERT OR IGNORE INTO equipment_categories(category_id, name) "
            "VALUES (1, 'Electronics')"
        )
        connection.execute(
            "INSERT OR IGNORE INTO equipment_items(item_id, lab_assistant_id, category_id, name, description) "
            "VALUES (1, 1, 1, 'Microcontroller Kit', 'A board, USB cable, and sensor set')"
        )
    connection.commit()


def _parse_period(payload: dict) -> tuple[str, str]:
    try:
        start = date.fromisoformat(str(payload["requested_from"]))
        end = date.fromisoformat(str(payload["requested_until"]))
    except (KeyError, TypeError, ValueError) as exc:
        raise LoanError("Use ISO dates for requested_from and requested_until", 400) from exc
    if end <= start:
        raise LoanError("requested_until must be after requested_from", 400)
    return start.isoformat(), end.isoformat()


def _item_is_available(
    connection: sqlite3.Connection,
    item_id: int,
    start: str,
    end: str,
    exclude_request_id: int | None = None,
) -> bool:
    sql = """SELECT 1 FROM loan_requests
             WHERE item_id = ? AND status IN ('Approved', 'Issued')
               AND requested_from < ? AND requested_until > ?"""
    args: list[object] = [item_id, end, start]
    if exclude_request_id is not None:
        sql += " AND request_id != ?"
        args.append(exclude_request_id)
    return connection.execute(sql, args).fetchone() is None


def _request_dict(row: sqlite3.Row) -> dict:
    return {key: row[key] for key in row.keys()}


def create_request(
    connection: sqlite3.Connection, payload: dict, email_available: bool = True
) -> dict:
    try:
        student_id = int(payload["student_id"])
        item_id = int(payload["item_id"])
        purpose = str(payload["purpose"]).strip()
        start, end = _parse_period(payload)
    except (KeyError, TypeError, ValueError) as exc:
        raise LoanError("student_id, item_id, purpose, and dates are required", 400) from exc
    if not purpose:
        raise LoanError("purpose must not be empty", 400)

    connection.execute("BEGIN IMMEDIATE")
    try:
        student = connection.execute(
            "SELECT student_id, eligible FROM students WHERE student_id = ?", (student_id,)
        ).fetchone()
        if student is None:
            raise LoanError("Student was not found", 404)
        if not student["eligible"]:
            raise LoanError("Student is not eligible to borrow equipment")
        if connection.execute(
            "SELECT 1 FROM loan_requests WHERE student_id = ? AND item_id = ? "
            "AND status IN ('Requested', 'Approved', 'Issued')",
            (student_id, item_id),
        ).fetchone():
            raise LoanError("Student already has an active request for this item")
        item = connection.execute(
            "SELECT lab_assistants.email AS assistant_email FROM equipment_items "
            "JOIN lab_assistants USING (lab_assistant_id) WHERE item_id = ?",
            (item_id,),
        ).fetchone()
        if item is None:
            raise LoanError("Equipment item was not found", 404)
        if not _item_is_available(connection, item_id, start, end):
            raise LoanError("Equipment item is unavailable for the requested period")

        cursor = connection.execute(
            "INSERT INTO loan_requests(student_id, item_id, submitted_at, requested_from, requested_until, purpose, status) "
            "VALUES (?, ?, CURRENT_TIMESTAMP, ?, ?, ?, 'Requested')",
            (student_id, item_id, start, end, purpose),
        )
        request_id = cursor.lastrowid
        outbox_cursor = connection.execute(
            "INSERT INTO outbox(recipient, subject, created_at, sent_at) "
            "VALUES (?, ?, CURRENT_TIMESTAMP, NULL)",
            (item["assistant_email"], f"Equipment loan request #{request_id}"),
        )
        if email_available:
            connection.execute(
                "UPDATE outbox SET sent_at = CURRENT_TIMESTAMP WHERE id = ?",
                (outbox_cursor.lastrowid,),
            )
        row = connection.execute(
            "SELECT * FROM loan_requests WHERE request_id = ?", (request_id,)
        ).fetchone()
        connection.commit()
        return _request_dict(row)
    except Exception:
        connection.rollback()
        raise


def transition_request(
    connection: sqlite3.Connection, request_id: int, event: str
) -> dict:
    connection.execute("BEGIN IMMEDIATE")
    try:
        row = connection.execute(
            "SELECT * FROM loan_requests WHERE request_id = ?", (request_id,)
        ).fetchone()
        if row is None:
            raise LoanError("Loan request was not found", 404)

        current = row["status"]
        if current == "Requested" and event == "approve":
            student = connection.execute(
                "SELECT eligible FROM students WHERE student_id = ?", (row["student_id"],)
            ).fetchone()
            if not student["eligible"]:
                raise LoanError("Student is no longer eligible to borrow equipment")
            if not _item_is_available(
                connection,
                row["item_id"],
                row["requested_from"],
                row["requested_until"],
                exclude_request_id=request_id,
            ):
                raise LoanError("Equipment item was approved for an overlapping period")

        target = _next_status(current, event)
        if target != current:
            connection.execute(
                "UPDATE loan_requests SET status = ? WHERE request_id = ?", (target, request_id)
            )
        updated = connection.execute(
            "SELECT * FROM loan_requests WHERE request_id = ?", (request_id,)
        ).fetchone()
        connection.commit()
        return _request_dict(updated)
    except Exception:
        connection.rollback()
        raise


def retry_pending_notifications(
    connection: sqlite3.Connection, email_available: bool = True
) -> int:
    if not email_available:
        return 0
    cursor = connection.execute(
        "UPDATE outbox SET sent_at = CURRENT_TIMESTAMP WHERE sent_at IS NULL"
    )
    connection.commit()
    return cursor.rowcount


def equipment_list(connection: sqlite3.Connection) -> list[dict]:
    return [
        {key: row[key] for key in row.keys()}
        for row in connection.execute(
            "SELECT equipment_items.item_id, equipment_items.name, equipment_items.description, "
            "equipment_categories.name AS category, lab_assistants.name AS responsible_assistant "
            "FROM equipment_items "
            "JOIN equipment_categories USING (category_id) "
            "JOIN lab_assistants USING (lab_assistant_id) ORDER BY equipment_items.item_id"
        )
    ]


def equipment_availability(
    connection: sqlite3.Connection, item_id: int, start: str, end: str
) -> dict:
    start, end = _parse_period({"requested_from": start, "requested_until": end})
    row = connection.execute(
        "SELECT equipment_items.item_id, equipment_items.name, equipment_items.description, "
        "equipment_categories.name AS category, lab_assistants.name AS responsible_assistant "
        "FROM equipment_items "
        "JOIN equipment_categories USING (category_id) "
        "JOIN lab_assistants USING (lab_assistant_id) WHERE equipment_items.item_id = ?",
        (item_id,),
    ).fetchone()
    if row is None:
        raise LoanError("Equipment item was not found", 404)
    result = {key: row[key] for key in row.keys()}
    result["available"] = _item_is_available(connection, item_id, start, end)
    return result


class ApiHandler(BaseHTTPRequestHandler):
    connection: sqlite3.Connection
    email_available = True

    def _send_json(self, status: int, value: object) -> None:
        body = json.dumps(value).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> dict:
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length > 65536:
                raise LoanError("Request body is too large", 413)
            value = json.loads(self.rfile.read(length) or b"{}")
            if not isinstance(value, dict):
                raise LoanError("JSON body must be an object", 400)
            return value
        except json.JSONDecodeError as exc:
            raise LoanError("Malformed JSON body", 400) from exc

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        availability_match = re.fullmatch(r"/equipment/(\d+)/availability", path)
        if availability_match:
            query = parse_qs(parsed.query)
            try:
                result = equipment_availability(
                    self.connection,
                    int(availability_match.group(1)),
                    query.get("from", [""])[0],
                    query.get("until", [""])[0],
                )
                self._send_json(200, result)
            except LoanError as exc:
                self._send_json(exc.status, {"error": str(exc)})
            return
        if path == "/equipment":
            self._send_json(200, equipment_list(self.connection))
            return
        match = re.fullmatch(r"/requests/(\d+)", path)
        if match:
            row = self.connection.execute(
                "SELECT * FROM loan_requests WHERE request_id = ?", (int(match.group(1)),)
            ).fetchone()
            if row is None:
                self._send_json(404, {"error": "Loan request was not found"})
            else:
                self._send_json(200, _request_dict(row))
            return
        self._send_json(404, {"error": "Route not found"})

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        try:
            if path == "/requests":
                result = create_request(self.connection, self._read_json(), self.email_available)
                self._send_json(201, result)
                return
            if path == "/notifications/retry":
                retried = retry_pending_notifications(self.connection, self.email_available)
                self._send_json(200, {"sent": retried})
                return
            match = re.fullmatch(r"/requests/(\d+)/(approve|reject|cancel|issue|return)", path)
            if match:
                result = transition_request(
                    self.connection, int(match.group(1)), match.group(2)
                )
                self._send_json(200, result)
                return
            self._send_json(404, {"error": "Route not found"})
        except LoanError as exc:
            self._send_json(exc.status, {"error": str(exc)})

    def log_message(self, fmt: str, *args: object) -> None:
        print("%s - %s" % (self.address_string(), fmt % args))


def main() -> None:
    database_path = Path(os.environ.get("LOAN_DB_PATH", "equipment-loans.sqlite3"))
    connection = sqlite3.connect(database_path, timeout=10)
    connection.row_factory = sqlite3.Row
    initialize_database(connection, seed=True)
    handler = type("ConfiguredApiHandler", (ApiHandler,), {
        "connection": connection,
        "email_available": os.environ.get("SIMULATE_EMAIL_FAILURE") != "1",
    })
    server = HTTPServer(("127.0.0.1", 8000), handler)
    print(f"Equipment Loan API listening on http://{server.server_address[0]}:{server.server_address[1]}")
    print(f"SQLite database: {database_path}; e-mail simulation available: {handler.email_available}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping server")
    finally:
        server.server_close()
        connection.close()


if __name__ == "__main__":
    main()
