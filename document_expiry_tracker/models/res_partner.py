from odoo import api, fields, models


class ResPartner(models.Model):
    _inherit = "res.partner"

    expiry_document_ids = fields.One2many(
        "expiry.document",
        "partner_id",
        string="Expiry documents",
    )
    expiry_document_count = fields.Integer(
        compute="_compute_expiry_document_count",
    )
    expiry_document_expired_count = fields.Integer(
        compute="_compute_expiry_document_count",
    )

    @api.depends("expiry_document_ids", "expiry_document_ids.state")
    def _compute_expiry_document_count(self):
        for rec in self:
            rec.expiry_document_count = len(rec.expiry_document_ids)
            rec.expiry_document_expired_count = len(
                rec.expiry_document_ids.filtered(lambda d: d.state == "expired")
            )

    def action_open_expiry_documents(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": "Expiry documents",
            "res_model": "expiry.document",
            "view_mode": "list,form,kanban,calendar",
            "domain": [("partner_id", "=", self.id)],
            "context": {"default_partner_id": self.id},
        }
