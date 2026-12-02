{
    "name": "Document Expiry Tracker",
    "version": "19.0.1.0.0",
    "summary": "Track expiry dates of any document linked to any record, with reminders.",
    "description": """
Generic expiry tracker for licenses, residence permits, insurance policies,
vehicle registrations, certificates, or any other document that must not
expire unnoticed. Documents are linked to any Odoo model via a reference
field (configurable allow-list), fall into states ``valid`` / ``expiring``
/ ``expired`` based on configurable alert offsets per document type, and
generate activities on the responsible user ahead of expiry without
duplicating reminders when the cron runs more than once a day. A renewal
wizard pre-fills a new document from the old one and keeps the two linked
through a renewal chain.
""",
    "author": "Jawaher Amara",
    "website": "https://github.com/AJawaher/odoo-document-expiry",
    "license": "LGPL-3",
    "category": "Tools",
    "depends": ["mail"],
    "data": [
        "security/expiry_security.xml",
        "security/ir.model.access.csv",
        "data/ir_cron.xml",
        "wizards/expiry_document_renewal_wizard_views.xml",
        "wizards/expiry_document_report_wizard_views.xml",
        "views/expiry_document_type_views.xml",
        "views/expiry_document_views.xml",
        "views/res_config_settings_views.xml",
        "views/res_partner_views.xml",
        "views/menus.xml",
        "reports/expiry_document_report.xml",
        "reports/report_action.xml",
    ],
    "demo": [
        "demo/demo.xml",
    ],
    "installable": True,
    "application": True,
}
