from odoo import api, fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    expiry_allowed_model_ids = fields.Many2many(
        "ir.model",
        "res_config_settings_ir_model_expiry_rel",
        "settings_id",
        "model_id",
        string="Allowed models for expiry documents",
        help=(
            "Models that can be linked to an expiry document via the "
            "'Linked record' field. Defaults to res.partner, hr.employee, "
            "fleet.vehicle when left empty."
        ),
    )

    @api.model
    def get_values(self):
        values = super().get_values()
        param = self.env["ir.config_parameter"].sudo().get_param(
            "document_expiry_tracker.allowed_model_ids", ""
        )
        ids = [int(x) for x in (param.split(",") if param else []) if x.strip().isdigit()]
        values["expiry_allowed_model_ids"] = [(6, 0, ids)]
        return values

    def set_values(self):
        super().set_values()
        ids_str = ",".join(str(i) for i in self.expiry_allowed_model_ids.ids)
        self.env["ir.config_parameter"].sudo().set_param(
            "document_expiry_tracker.allowed_model_ids", ids_str
        )
