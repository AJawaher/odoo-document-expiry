from odoo.exceptions import UserError
from odoo.tests.common import tagged

from .common import ExpiryCommon


@tagged("post_install", "-at_install")
class TestRenewal(ExpiryCommon):
    def test_renewal_creates_new_doc_and_links_chain(self):
        source = self._make_doc(
            days_from_today=-5,
            name="Old license",
            issue_date=self._days_from_today(-365),
        )
        wizard = self.env["expiry.document.renewal.wizard"].create(
            {
                "source_document_id": source.id,
                "name": "New license",
                "expiry_date": self._days_from_today(360),
                "archive_source": True,
            }
        )
        action = wizard.action_confirm()
        new_doc = self.Document.browse(action["res_id"])
        self.assertTrue(new_doc.exists())
        self.assertEqual(new_doc.renewal_of_id, source)
        self.assertEqual(source.renewed_by_id, new_doc)
        self.assertFalse(source.active, "Source should be archived")
        self.assertEqual(new_doc.type_id, source.type_id)
        self.assertEqual(new_doc.responsible_id, source.responsible_id)

    def test_renewal_without_archive_keeps_source_active(self):
        source = self._make_doc(days_from_today=10)
        wizard = self.env["expiry.document.renewal.wizard"].create(
            {
                "source_document_id": source.id,
                "name": "New",
                "expiry_date": self._days_from_today(400),
                "archive_source": False,
            }
        )
        wizard.action_confirm()
        self.assertTrue(source.active)

    def test_cannot_renew_already_renewed_document(self):
        source = self._make_doc(days_from_today=10)
        wizard = self.env["expiry.document.renewal.wizard"].create(
            {
                "source_document_id": source.id,
                "name": "First renewal",
                "expiry_date": self._days_from_today(400),
            }
        )
        wizard.action_confirm()
        wizard2 = self.env["expiry.document.renewal.wizard"].create(
            {
                "source_document_id": source.id,
                "name": "Second attempt",
                "expiry_date": self._days_from_today(700),
            }
        )
        with self.assertRaises(UserError):
            wizard2.action_confirm()

    def test_renewal_default_get_prefills_from_source(self):
        source = self._make_doc(
            days_from_today=30,
            name="Old",
            reference="REF-1",
            issue_date=self._days_from_today(-335),
        )
        wizard = self.env["expiry.document.renewal.wizard"].with_context(
            default_source_document_id=source.id
        ).create({})
        # default_get fills name/reference/expiry_date from source.
        self.assertEqual(wizard.name, "Old")
        self.assertEqual(wizard.reference, "REF-1")
        self.assertTrue(wizard.expiry_date > source.expiry_date)
