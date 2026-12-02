from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError


class ExpiryDocumentRenewalWizard(models.TransientModel):
    _name = "expiry.document.renewal.wizard"
    _description = "Expiry document renewal wizard"

    source_document_id = fields.Many2one(
        "expiry.document",
        required=True,
        readonly=True,
    )
    name = fields.Char(required=True)
    reference = fields.Char()
    issue_date = fields.Date(default=fields.Date.context_today)
    expiry_date = fields.Date(required=True)
    archive_source = fields.Boolean(
        default=True,
        string="Archive the old document",
    )

    @api.model
    def default_get(self, fields_list):
        values = super().default_get(fields_list)
        source_id = self.env.context.get("default_source_document_id")
        if source_id:
            source = self.env["expiry.document"].browse(source_id)
            values.setdefault("name", source.name)
            values.setdefault("reference", source.reference)
            if source.expiry_date:
                # Default renewal span = original validity (fallback 1 year).
                span = (
                    (source.expiry_date - source.issue_date).days
                    if source.issue_date
                    else 365
                )
                values.setdefault(
                    "expiry_date",
                    source.expiry_date + timedelta(days=max(span, 30)),
                )
        return values

    def action_confirm(self):
        self.ensure_one()
        source = self.source_document_id
        if not source:
            raise UserError(_("Source document is required."))
        if source.renewed_by_id:
            raise UserError(
                _("This document has already been renewed by '%s'.")
                % source.renewed_by_id.display_name
            )
        new_doc = self.env["expiry.document"].create(
            {
                "name": self.name,
                "reference": self.reference,
                "type_id": source.type_id.id,
                "issue_date": self.issue_date,
                "expiry_date": self.expiry_date,
                "res_ref": (
                    f"{source.res_ref._name},{source.res_ref.id}"
                    if source.res_ref
                    else False
                ),
                "partner_id": source.partner_id.id,
                "responsible_id": source.responsible_id.id,
                "company_id": source.company_id.id,
                "renewal_of_id": source.id,
                "notes": source.notes,
            }
        )
        source.renewed_by_id = new_doc.id
        if self.archive_source:
            source.active = False
        source.message_post(
            body=_(
                "Renewed by <a href=\"#\" data-oe-model=\"expiry.document\" "
                "data-oe-id=\"%(id)d\">%(name)s</a>.",
                id=new_doc.id,
                name=new_doc.display_name,
            )
        )
        return {
            "type": "ir.actions.act_window",
            "res_model": "expiry.document",
            "res_id": new_doc.id,
            "view_mode": "form",
            "target": "current",
        }
