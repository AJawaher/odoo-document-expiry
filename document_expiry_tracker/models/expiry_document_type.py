import re

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

_ALERT_OFFSETS_RE = re.compile(r"^\s*(\d+\s*(,\s*\d+\s*)*)?$")


class ExpiryDocumentType(models.Model):
    _name = "expiry.document.type"
    _description = "Expiry Document Type"
    _order = "name"

    name = fields.Char(required=True, translate=True)
    code = fields.Char(help="Short internal code (optional).")
    alert_offsets = fields.Char(
        string="Alert offsets (days)",
        default="30,7,0",
        required=True,
        help=(
            "Comma-separated list of non-negative integers, in days before "
            "expiry. One activity will be created per offset, exactly once "
            "per document (D-30, D-7, and D-day by default)."
        ),
    )
    default_responsible_id = fields.Many2one(
        "res.users",
        string="Default responsible",
        help=(
            "Default responsible assigned to new documents of this type. "
            "The responsible receives the expiry activities."
        ),
    )
    color = fields.Integer(default=0)
    active = fields.Boolean(default=True)
    company_id = fields.Many2one(
        "res.company",
        default=lambda self: self.env.company,
        index=True,
    )

    @api.constrains("alert_offsets")
    def _check_alert_offsets(self):
        for rec in self:
            value = (rec.alert_offsets or "").strip()
            if not value:
                raise ValidationError(
                    _("Alert offsets cannot be empty; use 0 for a D-day reminder.")
                )
            if not _ALERT_OFFSETS_RE.match(value):
                raise ValidationError(
                    _(
                        "Alert offsets must be a comma-separated list of "
                        "non-negative integers (e.g. '30,7,0'). Got: %(value)s",
                        value=rec.alert_offsets,
                    )
                )

    def _parsed_offsets(self):
        """Return the alert offsets as a sorted-desc list of ints.

        Sorted descending so cron fires the earliest (largest offset) first.
        """
        self.ensure_one()
        raw = (self.alert_offsets or "").strip()
        if not raw:
            return []
        return sorted({int(p.strip()) for p in raw.split(",") if p.strip()}, reverse=True)
