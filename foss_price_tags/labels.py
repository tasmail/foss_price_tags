"""A new Label Print from Items or from a receipt of goods."""

from math import ceil

import frappe
from frappe import _
from frappe.utils import flt

SOURCES = ("Item", "Purchase Receipt", "Purchase Invoice")


@frappe.whitelist()
def make_label_print(doctype: str, names: str | list):
	"""An unsaved Label Print: one label per selected Item, or one per received stock unit (rounded up)."""
	if doctype not in SOURCES:
		frappe.throw(_("Labels cannot be made from {0}.").format(_(doctype)))
	quantities = {}
	doc = frappe.new_doc("Label Print")
	doc.check_permission("create")
	for name in frappe.parse_json(names) if isinstance(names, str) else names:
		source = frappe.get_doc(doctype, name)
		source.check_permission("read")
		if doctype == "Item":
			if not source.has_variants:  # a template has no price of its own
				quantities[source.name] = 1
			continue
		doc.company = source.company
		for row in source.items:
			if row.item_code and flt(row.stock_qty) > 0:
				quantities[row.item_code] = quantities.get(row.item_code, 0) + flt(row.stock_qty)
	if not quantities:
		frappe.throw(_("There is nothing to print a label for."))
	for item_code, quantity in quantities.items():
		doc.append("items", {"item_code": item_code, "qty": ceil(flt(quantity, 6))})
	doc.set_item_details()
	return doc
