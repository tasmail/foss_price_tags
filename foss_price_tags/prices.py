"""The price a buyer pays today, for tags and labels."""

import frappe
from erpnext.accounts.party import get_default_tax_template
from erpnext.stock.get_item_details import get_item_prices_for_stock_uom, get_item_tax_template
from frappe import _
from frappe.utils import escape_html, flt, today

from foss_price_tags.rules import NOT_APPLICABLE, vat_percent
from foss_price_tags.setup.fields import WITHOUT_VAT

SALES_TEMPLATE = "Sales Taxes and Charges Template"


def rate_precision(currency):
	return frappe.get_precision("Item Price", "price_list_rate", currency=currency)


def not_set_message(price_list):
	return _("Choose in Price List {0} whether its prices are stored with VAT or without VAT.").format(
		escape_html(price_list)
	)


def names(items, limit=20):
	"""Item codes for a message: escaped, at most `limit` of them."""
	items = sorted(items)
	return ", ".join(escape_html(item) for item in items[:limit]) + (", …" if len(items) > limit else "")


def consumer_prices(price_list, item_codes, company):
	"""`{item_code: price}` with VAT, per stock unit; an item without a current price is left out. Throws when the
	price list does not say how its prices are stored, and when the VAT of an item cannot be told."""
	rows = get_item_prices_for_stock_uom({"price_list": price_list, "transaction_date": today()}, item_codes)
	prices = {code: flt(row.price_list_rate) for code, row in rows.items() if flt(row.price_list_rate)}
	if not prices:
		return {}
	mode, currency = frappe.db.get_value("Price List", price_list, ["price_vat_mode", "currency"])
	if not mode:
		frappe.throw(not_set_message(price_list))
	if mode == WITHOUT_VAT:
		prices = add_vat(prices, company)
	precision = rate_precision(currency)
	return {code: flt(price, precision) for code, price in prices.items()}


def add_vat(prices, company):
	template = get_default_tax_template(SALES_TEMPLATE, company)
	sales_taxes = frappe.get_cached_doc(SALES_TEMPLATE, template).taxes if template else []
	percents = {
		code: vat_percent(sales_taxes, item_taxes(code, price, company)) for code, price in prices.items()
	}
	unknown = [code for code, percent in percents.items() if percent is None]
	if unknown:
		frappe.throw(
			_(
				"The VAT of these items is not known: {0}. Give the items or their Item Group an Item Tax Template "
				"with one rate, or make a Sales Taxes and Charges Template with the tax on top of the net total "
				"the default one of {1}."
			).format(names(unknown), escape_html(company))
		)
	return {code: price * (1 + percents[code] / 100) for code, price in prices.items()}


def item_taxes(item_code, price, company):
	"""`{account: rate}` of the Item Tax Template that ERPNext gives the item on a sale today: the item's own, else
	that of its Item Group or the nearest parent group. None when there is none."""
	template = get_item_tax_template(
		{"item_code": item_code, "company": company, "transaction_date": today(), "base_net_rate": price}
	)
	if not template:
		return None
	return {
		row.tax_type: NOT_APPLICABLE if row.not_applicable else flt(row.tax_rate)
		for row in frappe.get_cached_doc("Item Tax Template", template).taxes
	}
