"""The price a buyer pays today, for tags and labels."""

import frappe
from erpnext.accounts.doctype.tax_rule.tax_rule import get_tax_template
from erpnext.accounts.party import get_default_tax_template
from erpnext.stock.get_item_details import get_item_prices_for_stock_uom, get_item_tax_template
from frappe import _
from frappe.utils import cint, escape_html, flt, today

from foss_price_tags.rules import NOT_APPLICABLE, vat_rates
from foss_price_tags.setup.fields import WITHOUT_VAT

SALES_TEMPLATE = "Sales Taxes and Charges Template"


def rate_precision(currency):
	return frappe.get_precision("Item Price", "price_list_rate", currency=currency)


def not_set_message(price_list):
	return _("Choose in Price List {0} whether its prices are stored with VAT or without VAT.").format(
		escape_html(price_list)
	)


def other_currency_message(price_list):
	return _("The currency of Price List {0} is not the currency of the company.").format(
		escape_html(price_list)
	)


def names(items, limit=20):
	"""Item codes for a message: escaped, at most `limit` of them."""
	items = sorted(items)
	return ", ".join(escape_html(item) for item in items[:limit]) + (", …" if len(items) > limit else "")


def consumer_prices(price_list, item_codes, company):
	"""`{item_code: price}` with VAT, per stock unit; an item without a current price is left out. Throws when the
	price list does not say how its prices are stored, and when the VAT a sale adds is not certain."""
	rows = get_item_prices_for_stock_uom({"price_list": price_list, "transaction_date": today()}, item_codes)
	mode, currency = frappe.db.get_value("Price List", price_list, ["price_vat_mode", "currency"])
	precision = rate_precision(currency)
	prices = {code: flt(row.price_list_rate, precision) for code, row in rows.items()}
	prices = {code: price for code, price in prices.items() if price}
	if not prices:
		return {}
	if not mode:
		frappe.throw(not_set_message(price_list))
	if mode == WITHOUT_VAT:
		if currency != frappe.get_cached_value("Company", company, "default_currency"):
			frappe.throw(
				other_currency_message(price_list)
			)  # the price limits of item taxes are in the company's
		prices = add_vat(prices, price_list, company, precision)
	return prices


def add_vat(prices, price_list, company, precision):
	"""The price plus each tax rounded on its own, like the total of an invoice for one piece."""
	template = sales_template(price_list, company)
	sales_taxes = frappe.get_cached_doc(SALES_TEMPLATE, template).taxes if template else []
	# the server reads the setting, the sales form its copy among the defaults; they can differ
	setting = "add_taxes_from_item_tax_template"
	adds_item_taxes = cint(frappe.db.get_single_value("Accounts Settings", setting)) or cint(
		frappe.db.get_default(setting)
	)
	result, uncertain = {}, []
	for code, price in prices.items():
		item_template = item_tax_template(code, price, company)
		rates = None
		# another template at price 0: it depends on the price, and a sale can keep the one it took first
		if item_template == item_tax_template(code, 0, company):
			rates = vat_rates(sales_taxes, item_taxes(item_template), adds_item_taxes)
		if rates is None:
			uncertain.append(code)
		else:
			taxes = sum(flt(price * flt(rate) / 100, precision) for rate in rates)
			result[code] = flt(price + taxes, precision)
	if uncertain:
		frappe.throw(
			_(
				"It is not certain what VAT a sale of these items adds: {0}. {1} needs a default Sales Taxes and Charges "
				"Template with the tax on top of the net total, and the same template in the POS Profiles and the Tax "
				"Rules for every customer. The Item Tax Template of an item must not depend on its price or name other "
				"tax accounts."
			).format(names(uncertain), escape_html(company))
		)
	return result


def sales_template(price_list, company):
	"""The default Sales Taxes and Charges Template, or None when a Tax Rule for every customer or a POS Profile with
	this price list makes a sale use other taxes."""
	default = get_default_tax_template(SALES_TEMPLATE, company)
	rule = get_tax_template(
		today(), {"tax_type": "Sales", "company": company, "customer": None, "customer_group": None}
	)
	if rule and rule != default:
		return None
	profiles = frappe.get_all(
		"POS Profile",
		filters={"company": company, "disabled": 0, "selling_price_list": ["in", [price_list, ""]]},
		fields=["taxes_and_charges", "tax_category"],
	)
	if any(profile.taxes_and_charges != default or profile.tax_category for profile in profiles):
		return None
	return default


def item_tax_template(item_code, price, company):
	"""The Item Tax Template that ERPNext gives the item on a sale today: the item's own, else that of its Item Group or
	the nearest parent group."""
	return get_item_tax_template(
		{"item_code": item_code, "company": company, "transaction_date": today(), "base_net_rate": price}
	)


def item_taxes(template):
	if not template:
		return None
	return {
		row.tax_type: NOT_APPLICABLE if row.not_applicable else flt(row.tax_rate)
		for row in frappe.get_cached_doc("Item Tax Template", template).taxes
	}
