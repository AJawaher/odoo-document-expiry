from odoo.exceptions import ValidationError
from odoo.tests.common import tagged

from .common import ExpiryCommon


@tagged("post_install", "-at_install")
class TestResRefAllowList(ExpiryCommon):
    def _set_allowed(self, model_names):
        ids = self.env["ir.model"].search([("model", "in", list(model_names))]).ids
        self.env["ir.config_parameter"].sudo().set_param(
            "document_expiry_tracker.allowed_model_ids",
            ",".join(str(i) for i in ids),
        )

    def test_default_allow_list_covers_res_partner(self):
        # Fresh install has no config param set; default is res.partner, etc.
        self.env["ir.config_parameter"].sudo().set_param(
            "document_expiry_tracker.allowed_model_ids", ""
        )
        partner = self.env["res.partner"].create({"name": "Linkable"})
        doc = self.Document.create(
            {
                "name": "OK",
                "type_id": self.type_30_7_0.id,
                "expiry_date": self._days_from_today(10),
                "res_ref": f"res.partner,{partner.id}",
            }
        )
        self.assertEqual(doc.res_ref._name, "res.partner")

    def test_rejects_res_ref_outside_allow_list(self):
        # Allow-list limited to res.company; res.partner should now fail.
        self._set_allowed(["res.company"])
        partner = self.env["res.partner"].create({"name": "Not allowed"})
        with self.assertRaises(ValidationError):
            self.Document.create(
                {
                    "name": "BAD",
                    "type_id": self.type_30_7_0.id,
                    "expiry_date": self._days_from_today(10),
                    "res_ref": f"res.partner,{partner.id}",
                }
            )

    def test_settings_roundtrip(self):
        self._set_allowed(["res.partner", "res.users"])
        settings = self.env["res.config.settings"].create({})
        values = settings.get_values()
        allowed_ids = values["expiry_allowed_model_ids"][0][2]
        model_names = self.env["ir.model"].browse(allowed_ids).mapped("model")
        self.assertCountEqual(model_names, ["res.partner", "res.users"])
