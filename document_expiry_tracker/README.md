# Document Expiry Tracker

Track expiry dates of any document linked to any record (trade licenses,
residence permits, insurance policies, vehicle registrations, certificates),
and get reminded before they expire.

## Why this exists

Odoo only tracks expiry in a handful of isolated places (an employee's work
permit, a fleet contract). There is no generic tracker — until this module.
Any Odoo model can be linked (via a configurable allow-list), the state is
refreshed by a daily cron, and reminders land on the responsible user as
mail activities.

## Features

- **Generic link** — `fields.Reference` with a per-database allow-list of
  models (`res.partner`, `hr.employee`, `fleet.vehicle` by default).
- **Per-type alert offsets** (e.g. `30,7,0`) — one activity per crossed
  offset, exactly once, even when the cron runs twice in a day.
- **Three states** — `valid` / `expiring` / `expired`, refreshed on write
  and by the daily cron.
- **Renewal wizard** — pre-fills the new document from the old one, links
  the two in a renewal chain, and archives the old one.
- **Smart button on Contacts** — shows the document count, with a red
  badge if any are expired.
- **QWeb PDF summary report** — grouped by state then by type, over a
  date range picked in a wizard.
- **Record-level security** — users can read all documents but can only
  edit their own (where they are responsible); managers bypass.
- **Multi-company safe** — every record carries `company_id` and a
  dedicated multi-company record rule.

## Installation

```bash
# with odoo-dev-template running:
make install MODULE=document_expiry_tracker
```

## Configuration

Settings › Expiry Tracker › Allow-list — pick the models that may be
linked via the document's *Linked record* field. Leave empty to use the
default list (`res.partner`, `hr.employee`, `fleet.vehicle`).

Expiry › Configuration › Document types — create types with a name, a
code, and a comma-separated list of alert offsets (days before expiry).

## Technical highlights

| Skill | Where to look |
| --- | --- |
| Model + chatter + activities | `models/expiry_document.py` |
| State machine with no-dup cron | `_cron_recompute_and_alert` |
| `fields.Reference` + allow-list | `_get_res_ref_selection`, `res_config_settings` |
| Record rules, group hierarchy | `security/expiry_security.xml` |
| `TransientModel` wizard | `wizards/expiry_document_renewal_wizard.py` |
| QWeb PDF with wizard params | `reports/expiry_document_report.xml` |
| ≥85% test coverage (TransactionCase) | `tests/` |

## Compatibility

| Odoo | Branch | Status |
| --- | --- | --- |
| 19.0 | `19.0` | Supported |
| 20.0 | `20.0` | Planned (see `MIGRATION.md` once ported) |

## Screenshots to take

- `01_list.png` — list view with state decorations and search filters active.
- `02_form.png` — form with chatter, attachments, and the "Renew" header button.
- `03_kanban.png` — kanban grouped by state.
- `04_calendar.png` — calendar view colored by type.
- `05_partner_smart_button.png` — contact form with the expiry smart button.
- `06_settings.png` — allow-list configuration page.
- `07_report.png` — PDF of the Expiry summary.

## CI / coverage

[![CI](https://github.com/AJawaher/odoo-document-expiry/actions/workflows/ci.yml/badge.svg)](https://github.com/AJawaher/odoo-document-expiry/actions)

## License

LGPL-3.0 — see [LICENSE](../LICENSE).
