from odoo.tests.common import tagged

from .common import ExpiryCommon


@tagged("post_install", "-at_install")
class TestCronAlerts(ExpiryCommon):
    """
    The cron creates one `mail.activity` per crossed offset per document,
    and never duplicates, even when run multiple times in a day.
    """

    def _activities(self, doc):
        return self.env["mail.activity"].search(
            [
                ("res_model", "=", "expiry.document"),
                ("res_id", "=", doc.id),
            ]
        )

    def test_cron_creates_activity_for_expiring_doc(self):
        doc = self._make_doc(days_from_today=5)  # falls into D-7 bucket
        self.Document._cron_recompute_and_alert()
        activities = self._activities(doc)
        self.assertEqual(len(activities), 1)
        self.assertEqual(doc.last_alert_offset, 7)

    def test_cron_running_twice_same_day_does_not_duplicate(self):
        doc = self._make_doc(days_from_today=5)
        self.Document._cron_recompute_and_alert()
        self.Document._cron_recompute_and_alert()
        self.assertEqual(len(self._activities(doc)), 1)

    def test_cron_picks_largest_crossed_offset_once(self):
        # days_left=0 crosses offsets 30, 7, 0. We fire only the smallest
        # one (D-0), because that's the "nearest" unalerted reminder.
        doc = self._make_doc(days_from_today=0)
        self.Document._cron_recompute_and_alert()
        activities = self._activities(doc)
        self.assertEqual(len(activities), 1)
        self.assertEqual(doc.last_alert_offset, 0)

    def test_cron_does_not_alert_valid_documents(self):
        doc = self._make_doc(days_from_today=100)
        self.Document._cron_recompute_and_alert()
        self.assertFalse(self._activities(doc))
        self.assertEqual(doc.last_alert_offset, -1)

    def test_write_expiry_date_resets_alert_tracking(self):
        doc = self._make_doc(days_from_today=5)
        self.Document._cron_recompute_and_alert()
        self.assertEqual(doc.last_alert_offset, 7)
        # Push the expiry out: next cron must be able to re-alert when a
        # future offset is crossed again.
        doc.expiry_date = self._days_from_today(100)
        self.assertEqual(doc.last_alert_offset, -1)
        self.assertEqual(doc.state, "valid")

    def test_cron_skips_archived_documents(self):
        doc = self._make_doc(days_from_today=5)
        doc.active = False
        self.Document._cron_recompute_and_alert()
        self.assertFalse(self._activities(doc))

    def test_cron_updates_state_in_place(self):
        doc = self._make_doc(days_from_today=100)
        self.assertEqual(doc.state, "valid")
        # Backdate the expiry without hitting write(): simulate time passing.
        self.env.cr.execute(
            "UPDATE expiry_document SET expiry_date = expiry_date - INTERVAL '95 days' "
            "WHERE id = %s",
            (doc.id,),
        )
        doc.invalidate_recordset()
        self.Document._cron_recompute_and_alert()
        self.assertEqual(doc.state, "expiring")
