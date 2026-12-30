"""The custom fields on install and migrate; they are removed on uninstall."""

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

from foss_price_tags.setup.fields import custom_fields


def sync():
	create_custom_fields(custom_fields(), update=True)


def before_uninstall():
	"""The fields go; the Item Prices stay."""
	for doctype, fields in custom_fields().items():
		for field in fields:
			name = frappe.db.get_value("Custom Field", {"dt": doctype, "fieldname": field["fieldname"]})
			if name:
				frappe.delete_doc("Custom Field", name, ignore_permissions=True, force=True)
	frappe.clear_cache()
