from odoo.exceptions import AccessError
from odoo.tests.common import tagged

from .common import ExpiryCommon


@tagged("post_install", "-at_install")
class TestSecurityRules(ExpiryCommon):
    """
    Group `Expiry / User` can:
    - read all documents (no visibility restriction)
    - write/unlink only on documents where they are responsible
    Group `Expiry / Manager` has full access.
    """

    def test_user_can_read_other_users_document(self):
        doc = self._make_doc(days_from_today=10, responsible_id=self.user_bob.id)
        doc_as_alice = doc.with_user(self.user_alice)
        self.assertEqual(doc_as_alice.name, doc.name)

    def test_user_cannot_write_other_users_document(self):
        doc = self._make_doc(days_from_today=10, responsible_id=self.user_bob.id)
        with self.assertRaises(AccessError):
            doc.with_user(self.user_alice).write({"name": "Hijacked"})

    def test_user_can_write_own_document(self):
        doc = self._make_doc(days_from_today=10, responsible_id=self.user_alice.id)
        doc.with_user(self.user_alice).write({"name": "My edit"})
        self.assertEqual(doc.name, "My edit")

    def test_user_cannot_unlink_other_users_document(self):
        doc = self._make_doc(days_from_today=10, responsible_id=self.user_bob.id)
        with self.assertRaises(AccessError):
            doc.with_user(self.user_alice).unlink()

    def test_manager_bypasses_ownership_rule(self):
        manager = self.env["res.users"].create(
            {
                "name": "Manager",
                "login": "mgr@test",
                "email": "mgr@test",
                "groups_id": [
                    (6, 0, [self.env.ref("document_expiry_tracker.group_expiry_manager").id]),
                ],
            }
        )
        doc = self._make_doc(days_from_today=10, responsible_id=self.user_bob.id)
        doc.with_user(manager).write({"name": "Manager edit"})
        self.assertEqual(doc.name, "Manager edit")
