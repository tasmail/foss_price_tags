import barcodenumber
import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, fmt_money

from foss_price_tags.prices import consumer_prices, names, rate_precision

MAX_LABELS = 2000


class LabelPrint(Document):
	def validate(self):
		if not frappe.db.get_value("Price List", self.selling_price_list, "selling"):
			frappe.throw(_("Choose a selling price list."))
		self.set_item_details()
		if any(cint(row.qty) < 1 for row in self.items):
			frappe.throw(_("The quantity of labels must be at least 1 in every row."))
		if sum(cint(row.qty) for row in self.items) > MAX_LABELS:
			frappe.throw(_("One document prints at most {0} labels.").format(MAX_LABELS))

	def set_item_details(self):
		"""Name, stock unit and the first barcode of a single piece (a barcode of a box is not one)."""
		for row in self.items:
			item = frappe.get_cached_doc("Item", row.item_code)
			row.item_name = item.item_name
			row.uom = item.stock_uom
			row.barcode = next(
				(b.barcode for b in item.barcodes if b.uom in (None, "", item.stock_uom)), None
			)

	def before_print(self, settings=None):
		"""The labels for the print formats, one entry per label. The price is read now and never stored, so a document
		opened again prints today's price. The preview sends an unsaved document here: it is checked like a saved one."""
		self.validate()
		prices = consumer_prices(self.selling_price_list, [row.item_code for row in self.items], self.company)
		currency = frappe.db.get_value("Price List", self.selling_price_list, "currency")
		precision = rate_precision(currency)
		self.labels = []
		for row in self.items:
			price = prices.get(row.item_code)
			label = {
				"item_code": row.item_code,
				"item_name": row.item_name,
				"uom": row.uom,
				"barcode": row.barcode,
				"barcode_format": barcode_format(row.barcode),
				"price": fmt_money(price, precision, currency) if price else None,
			}
			self.labels += [label] * cint(row.qty)
		self.without_price = names({row.item_code for row in self.items} - set(prices))


def barcode_format(code):
	"""EAN-13 when the code is one, else Code 128 (any ASCII text); None when no bars can be drawn."""
	if not code or not code.isascii():
		return None
	if len(code) == 13 and code.isdigit() and barcodenumber.check_code("ean13", code):
		return "EAN13"
	return "CODE128"
