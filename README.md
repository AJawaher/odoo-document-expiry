# odoo-document-expiry

Repository of the [`document_expiry_tracker`](./document_expiry_tracker) module
— a generic expiry tracker for any Odoo record. See the module's own
[README](./document_expiry_tracker/README.md) for features, usage, and
screenshots.

## Developing

This repo uses the shared dev template at
<https://github.com/AJawaher/odoo-dev-template>. Clone both and symlink
this module's folder into the template's `addons/`:

```bash
git clone https://github.com/AJawaher/odoo-dev-template.git
git clone https://github.com/AJawaher/odoo-document-expiry.git
ln -s $(pwd)/odoo-document-expiry/document_expiry_tracker \
      odoo-dev-template/addons/document_expiry_tracker
cd odoo-dev-template
make up
make install MODULE=document_expiry_tracker
make test    MODULE=document_expiry_tracker
```

## License

LGPL-3.0 — see [LICENSE](./LICENSE).
