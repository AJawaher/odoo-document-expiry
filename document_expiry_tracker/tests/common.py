from datetime import date, timedelta

from odoo.tests.common import TransactionCase


class ExpiryCommon(TransactionCase):
    """Shared setUp for every test in the module."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Document = cls.env["expiry.document"]
        cls.DocumentType = cls.env["expiry.document.type"]

        cls.user_alice = cls.env["res.users"].create(
            {
                "name": "Alice",
                "login": "alice@test",
                "email": "alice@test",
                "groups_id": [
                    (6, 0, [cls.env.ref("document_expiry_tracker.group_expiry_user").id]),
                ],
            }
        )
        cls.user_bob = cls.env["res.users"].create(
            {
                "name": "Bob",
                "login": "bob@test",
                "email": "bob@test",
                "groups_id": [
                    (6, 0, [cls.env.ref("document_expiry_tracker.group_expiry_user").id]),
                ],
            }
        )

        cls.type_30_7_0 = cls.DocumentType.create(
            {
                "name": "License",
                "code": "LIC",
                "alert_offsets": "30,7,0",
            }
        )

    @classmethod
    def _days_from_today(cls, n):
        return date.today() + timedelta(days=n)

    @classmethod
    def _make_doc(cls, days_from_today, **overrides):
        values = {
            "name": "Doc",
            "type_id": cls.type_30_7_0.id,
            "expiry_date": cls._days_from_today(days_from_today),
            "responsible_id": cls.user_alice.id,
        }
        values.update(overrides)
        return cls.Document.create(values)
