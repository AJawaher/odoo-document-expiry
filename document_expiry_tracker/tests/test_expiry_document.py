from odoo.exceptions import ValidationError
from odoo.tests.common import tagged

from .common import ExpiryCommon


@tagged("post_install", "-at_install")
class TestExpiryState(ExpiryCommon):
    """State boundaries — the heart of the module.

    Offsets on the test type are 30, 7, 0. So:
    - days_left >= 31 → valid
    - 0 <= days_left <= 30 → expiring
    - days_left < 0 → expired
    """

    def test_state_at_d_minus_31(self):
        doc = self._make_doc(days_from_today=31)
        self.assertEqual(doc.state, "valid")

    def test_state_at_d_minus_30_is_expiring(self):
        doc = self._make_doc(days_from_today=30)
        self.assertEqual(doc.state, "expiring")

    def test_state_at_d_0_is_expiring(self):
        doc = self._make_doc(days_from_today=0)
        self.assertEqual(doc.state, "expiring")

    def test_state_at_d_plus_1_is_expired(self):
        doc = self._make_doc(days_from_today=-1)
        self.assertEqual(doc.state, "expired")

    def test_write_expiry_date_refreshes_state(self):
        doc = self._make_doc(days_from_today=100)
        self.assertEqual(doc.state, "valid")
        doc.expiry_date = self._days_from_today(5)
        self.assertEqual(doc.state, "expiring")
        doc.expiry_date = self._days_from_today(-5)
        self.assertEqual(doc.state, "expired")

    def test_days_left_search_resolves_to_expiry_date(self):
        future = self._make_doc(days_from_today=10)
        past = self._make_doc(days_from_today=-1)
        matches = self.Document.search([("days_left", "<=", 15)])
        self.assertIn(future, matches)
        self.assertIn(past, matches)
        matches = self.Document.search([("days_left", ">", 5)])
        self.assertIn(future, matches)
        self.assertNotIn(past, matches)


@tagged("post_install", "-at_install")
class TestAlertOffsetsValidation(ExpiryCommon):
    def test_rejects_empty_offsets(self):
        with self.assertRaises(ValidationError):
            self.DocumentType.create({"name": "Bad", "alert_offsets": ""})

    def test_rejects_non_numeric_offsets(self):
        with self.assertRaises(ValidationError):
            self.DocumentType.create({"name": "Bad", "alert_offsets": "30,seven,0"})

    def test_rejects_negative_offsets(self):
        with self.assertRaises(ValidationError):
            self.DocumentType.create({"name": "Bad", "alert_offsets": "30,-1,0"})

    def test_parsed_offsets_sorted_desc_and_deduped(self):
        t = self.DocumentType.create({"name": "OK", "alert_offsets": "7,30,30, 0 "})
        self.assertEqual(t._parsed_offsets(), [30, 7, 0])


@tagged("post_install", "-at_install")
class TestDbConstraints(ExpiryCommon):
    def test_sql_rejects_expiry_before_issue(self):
        with self.assertRaises(Exception):
            # SQL CHECK constraint, raises IntegrityError wrapped by Odoo.
            self.Document.create(
                {
                    "name": "X",
                    "type_id": self.type_30_7_0.id,
                    "issue_date": self._days_from_today(10),
                    "expiry_date": self._days_from_today(5),
                }
            )
