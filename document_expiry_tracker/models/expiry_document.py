from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

_EXPIRY_ACTIVITY_SUMMARY = _("Document expires soon")


class ExpiryDocument(models.Model):
    _name = "expiry.document"
    _description = "Expiry Document"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "expiry_date, id"

    name = fields.Char(required=True, tracking=True)
    reference = fields.Char(
        string="Document number",
        tracking=True,
        help="External number of the document (passport #, license #, …).",
    )
    type_id = fields.Many2one(
        "expiry.document.type",
        string="Type",
        required=True,
        ondelete="restrict",
        tracking=True,
    )

    issue_date = fields.Date(tracking=True)
    expiry_date = fields.Date(required=True, tracking=True)

    # Generic link to any allow-listed model. Users enter a model + id;
    # the allow-list is maintained on res.config.settings.
    res_ref = fields.Reference(
        selection="_get_res_ref_selection",
        string="Linked record",
        help="The business record this document belongs to.",
    )
    partner_id = fields.Many2one(
        "res.partner",
        string="Partner",
        help=(
            "Direct partner shortcut. Set it to show the smart button on the "
            "partner form. If res_ref points to a res.partner, this is kept "
            "in sync automatically."
        ),
    )

    responsible_id = fields.Many2one(
        "res.users",
        string="Responsible",
        default=lambda self: self.env.user,
        tracking=True,
        help="Receives the expiry activities.",
    )
    attachment_ids = fields.Many2many(
        "ir.attachment",
        "expiry_document_attachment_rel",
        "document_id",
        "attachment_id",
        string="Attachments",
    )
    notes = fields.Html()

    company_id = fields.Many2one(
        "res.company",
        default=lambda self: self.env.company,
        index=True,
    )
    active = fields.Boolean(default=True, tracking=True)

    days_left = fields.Integer(
        compute="_compute_days_left",
        search="_search_days_left",
        help="Days between today and expiry_date (negative when expired).",
    )
    state = fields.Selection(
        [
            ("valid", "Valid"),
            ("expiring", "Expiring soon"),
            ("expired", "Expired"),
        ],
        default="valid",
        required=True,
        tracking=True,
        index=True,
    )
    # Technical: largest offset already alerted on. Prevents the cron from
    # creating the same activity twice if it runs more than once a day, and
    # lets us fire the right offset when the cron is behind by several days.
    last_alert_offset = fields.Integer(default=-1, copy=False)

    # Renewal chain.
    renewal_of_id = fields.Many2one(
        "expiry.document",
        string="Renewal of",
        ondelete="set null",
        copy=False,
        help="Previous document this one renews.",
    )
    renewed_by_id = fields.Many2one(
        "expiry.document",
        string="Renewed by",
        ondelete="set null",
        copy=False,
        help="Newer document that replaces this one.",
    )

    _sql_constraints = [
        (
            "expiry_date_after_issue",
            "CHECK (issue_date IS NULL OR expiry_date >= issue_date)",
            "Expiry date must be on or after the issue date.",
        ),
    ]

    # ------------------------------------------------------------------
    # Compute / search
    # ------------------------------------------------------------------
    @api.depends("expiry_date")
    def _compute_days_left(self):
        today = fields.Date.context_today(self)
        for rec in self:
            rec.days_left = (rec.expiry_date - today).days if rec.expiry_date else 0

    def _search_days_left(self, operator, value):
        # Translate "days_left <op> value" into "expiry_date <op> today + value".
        if operator not in ("=", "!=", "<", "<=", ">", ">="):
            raise ValidationError(_("Unsupported operator for days_left: %s") % operator)
        today = fields.Date.context_today(self)
        return [("expiry_date", operator, today + timedelta(days=value))]

    # ------------------------------------------------------------------
    # Allow-list for the Reference field
    # ------------------------------------------------------------------
    @api.model
    def _get_res_ref_selection(self):
        ir_config = self.env["ir.config_parameter"].sudo()
        raw = ir_config.get_param("document_expiry_tracker.allowed_model_ids", "")
        model_ids = [int(x) for x in (raw.split(",") if raw else []) if x.strip().isdigit()]
        if not model_ids:
            # Sensible default so the module works out of the box.
            default_models = ("res.partner", "fleet.vehicle", "hr.employee")
            models_recs = self.env["ir.model"].sudo().search(
                [("model", "in", list(default_models))]
            )
        else:
            models_recs = self.env["ir.model"].sudo().browse(model_ids).exists()
        return [(m.model, m.name) for m in models_recs]

    @api.constrains("res_ref")
    def _check_res_ref_allowed(self):
        allowed = {m for m, _n in self._get_res_ref_selection()}
        for rec in self:
            if not rec.res_ref:
                continue
            model_name = rec.res_ref._name
            if model_name not in allowed:
                raise ValidationError(
                    _(
                        "Model '%(model)s' is not in the allow-list of models "
                        "that can be linked to an expiry document. Add it in "
                        "Settings › Expiry Tracker.",
                        model=model_name,
                    )
                )

    @api.onchange("res_ref")
    def _onchange_res_ref_sync_partner(self):
        if self.res_ref and self.res_ref._name == "res.partner":
            self.partner_id = self.res_ref.id

    @api.onchange("type_id")
    def _onchange_type_default_responsible(self):
        if self.type_id and self.type_id.default_responsible_id and not self.responsible_id:
            self.responsible_id = self.type_id.default_responsible_id

    # ------------------------------------------------------------------
    # State refresh — called by cron and by write()
    # ------------------------------------------------------------------
    def _compute_state_from_days_left(self, days_left, offsets):
        if days_left < 0:
            return "expired"
        if offsets and days_left <= max(offsets):
            return "expiring"
        return "valid"

    def _refresh_state(self):
        """Recompute state on `self` without touching last_alert_offset."""
        today = fields.Date.context_today(self)
        for rec in self:
            if not rec.expiry_date:
                continue
            days_left = (rec.expiry_date - today).days
            offsets = rec.type_id._parsed_offsets() if rec.type_id else []
            new_state = rec._compute_state_from_days_left(days_left, offsets)
            if rec.state != new_state:
                rec.state = new_state

    @api.model
    def _cron_recompute_and_alert(self):
        """Daily cron entry point.

        For each active document: recompute state, then create *one*
        mail.activity per crossed offset that has not already been alerted.
        `last_alert_offset` stores the largest offset already alerted; we
        only ever move it upward, so running the cron twice in one day is
        a no-op on the second run.
        """
        today = fields.Date.context_today(self)
        docs = self.search([("active", "=", True), ("expiry_date", "!=", False)])
        for rec in docs:
            offsets = rec.type_id._parsed_offsets() if rec.type_id else []
            days_left = (rec.expiry_date - today).days

            # 1) State.
            new_state = rec._compute_state_from_days_left(days_left, offsets)
            if rec.state != new_state:
                rec.state = new_state

            # 2) Activities. We fire the *largest* offset that has been
            # crossed but not yet alerted, which avoids spamming when the
            # cron is behind by several days.
            if not offsets:
                continue
            # Offsets are sorted descending. "Crossed" = days_left <= offset.
            crossed = [o for o in offsets if days_left <= o]
            if not crossed:
                continue
            target_offset = max(crossed)  # the smallest D-x not yet past
            if target_offset <= rec.last_alert_offset:
                continue  # already alerted or further ahead than this
            rec._create_expiry_activity(target_offset, days_left)
            rec.last_alert_offset = target_offset

    def _create_expiry_activity(self, offset, days_left):
        self.ensure_one()
        activity_type = self.env.ref("mail.mail_activity_data_todo", raise_if_not_found=False)
        if days_left < 0:
            note = _(
                "Document '%(name)s' expired %(days)d day(s) ago.",
                name=self.name,
                days=-days_left,
            )
        elif days_left == 0:
            note = _("Document '%(name)s' expires today.", name=self.name)
        else:
            note = _(
                "Document '%(name)s' expires in %(days)d day(s) (D-%(offset)d reminder).",
                name=self.name,
                days=days_left,
                offset=offset,
            )
        self.activity_schedule(
            activity_type_id=activity_type.id if activity_type else False,
            summary=_EXPIRY_ACTIVITY_SUMMARY,
            note=note,
            user_id=self.responsible_id.id or self.env.user.id,
            date_deadline=self.expiry_date or fields.Date.context_today(self),
        )

    # ------------------------------------------------------------------
    # Renewal
    # ------------------------------------------------------------------
    def action_open_renewal_wizard(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Renew document"),
            "res_model": "expiry.document.renewal.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {"default_source_document_id": self.id},
        }

    # ------------------------------------------------------------------
    # CRUD overrides to keep state fresh
    # ------------------------------------------------------------------
    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        records._refresh_state()
        return records

    def write(self, vals):
        res = super().write(vals)
        if any(f in vals for f in ("expiry_date", "type_id", "active")):
            # If the expiry window changed, reset the alert tracking so that
            # the next cron run can re-alert on the new timeline.
            if "expiry_date" in vals:
                for rec in self:
                    rec.last_alert_offset = -1
            self._refresh_state()
        return res
