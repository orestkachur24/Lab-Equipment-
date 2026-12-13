import sqlite3
import unittest

from src.app import (
    LoanError,
    create_request,
    equipment_availability,
    equipment_list,
    initialize_database,
    retry_pending_notifications,
    transition_request,
)


class LoanRequestTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        initialize_database(self.connection, seed=True)
        self.connection.execute(
            "INSERT INTO students(student_id, name, email, group_name, eligible) "
            "VALUES (2, 'Second Student', 'second@university.example', 'DEMO', 1)"
        )
        self.connection.commit()

    def tearDown(self):
        self.connection.close()

    def request(self, student_id=1, start="2027-01-12", end="2027-01-14", email=True):
        return create_request(
            self.connection,
            {
                "student_id": student_id,
                "item_id": 1,
                "requested_from": start,
                "requested_until": end,
                "purpose": "Embedded systems lab",
            },
            email_available=email,
        )

    def test_main_lifecycle(self):
        request = self.request()
        self.assertEqual(request["status"], "Requested")
        for event, expected in (
            ("approve", "Approved"),
            ("issue", "Issued"),
            ("return", "Returned"),
        ):
            request = transition_request(self.connection, request["request_id"], event)
            self.assertEqual(request["status"], expected)

    def test_equipment_list_includes_category_and_responsible_assistant(self):
        item = equipment_list(self.connection)[0]
        self.assertEqual(item["category"], "Electronics")
        self.assertEqual(item["responsible_assistant"], "Demo Lab Assistant")

    def test_availability_is_shown_for_the_requested_period(self):
        request = self.request()
        transition_request(self.connection, request["request_id"], "approve")
        overlapping = equipment_availability(
            self.connection, 1, "2027-01-13", "2027-01-15"
        )
        adjacent = equipment_availability(
            self.connection, 1, "2027-01-14", "2027-01-16"
        )
        self.assertFalse(overlapping["available"])
        self.assertTrue(adjacent["available"])

    def test_only_one_active_request_for_same_student_and_item(self):
        self.request()
        with self.assertRaisesRegex(LoanError, "active request"):
            self.request(start="2027-02-01", end="2027-02-03")

    def test_approval_rechecks_overlapping_reservation(self):
        first = self.request(student_id=1)
        second = self.request(student_id=2)
        transition_request(self.connection, first["request_id"], "approve")
        with self.assertRaisesRegex(LoanError, "overlapping period"):
            transition_request(self.connection, second["request_id"], "approve")

    def test_cancelled_request_cannot_be_approved(self):
        request = self.request()
        transition_request(self.connection, request["request_id"], "cancel")
        with self.assertRaisesRegex(LoanError, "not allowed"):
            transition_request(self.connection, request["request_id"], "approve")

    def test_repeated_approval_is_ignored(self):
        request = self.request()
        first = transition_request(self.connection, request["request_id"], "approve")
        second = transition_request(self.connection, request["request_id"], "approve")
        self.assertEqual(first["status"], "Approved")
        self.assertEqual(second["status"], "Approved")

    def test_unavailable_email_is_queued_and_can_be_retried(self):
        self.request(email=False)
        sent_at = self.connection.execute(
            "SELECT sent_at FROM outbox ORDER BY id DESC LIMIT 1"
        ).fetchone()[0]
        self.assertIsNone(sent_at)
        self.assertEqual(retry_pending_notifications(self.connection, email_available=False), 0)
        self.assertEqual(retry_pending_notifications(self.connection), 1)
        sent_at = self.connection.execute(
            "SELECT sent_at FROM outbox ORDER BY id DESC LIMIT 1"
        ).fetchone()[0]
        self.assertIsNotNone(sent_at)

    def test_invalid_period_is_rejected(self):
        with self.assertRaisesRegex(LoanError, "must be after"):
            self.request(start="2027-01-14", end="2027-01-12")


if __name__ == "__main__":
    unittest.main()
