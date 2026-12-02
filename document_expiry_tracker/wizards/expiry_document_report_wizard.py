from odoo import _, fields, models
from odoo.exceptions import ValidationError


class ExpiryDocumentReportWizard(models.TransientModel):
    _name = "expiry.document.report.wizard"
    _description = "Expiry summary report wizard"

    date_from = fields.Date(required=True, default=fields.Date.context_today)
    date_to = fields.Date(required=True)
    include_archived = fields.Boolean(default=False)
    type_ids = fields.Many2many("expiry.document.type", string="Types")

    def action_print(self):
        self.ensure_one()
        if self.date_to < self.date_from:
            raise ValidationError(_("End date must be on or after the start date."))
        domain = [
            ("expiry_date", ">=", self.date_from),
            ("expiry_date", "<=", self.date_to),
        ]
        if self.type_ids:
            domain.append(("type_id", "in", self.type_ids.ids))
        documents = self.env["expiry.document"].with_context(
            active_test=not self.include_archived
        ).search(domain)
        return self.env.ref(
            "document_expiry_tracker.action_report_expiry_summary"
        ).report_action(documents, data={"wizard_id": self.id})
