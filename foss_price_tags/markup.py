"""Selling prices from the purchase cost: price = cost x (1 + markup of the Item Group / 100), on a receipt."""

import frappe
from frappe import _
from frappe.utils import escape_html, flt, getdate, strip_html

from foss_price_tags.prices import names, not_set_message, rate_precision
from foss_price_tags.rules import split_prices


def on_submit(doc, method=None):
	"""Purchase Receipt, and Purchase Invoice that updates the stock. The receipt is submitted whatever happens to
	the prices: a problem is a message."""
	if doc.doctype == "Purchase Invoice" and not doc.update_stock:
		return
	if doc.is_return or doc.is_internal_transfer():
		return
	costs = received_costs(doc)
	items = marked_up_items(costs)
	if not items:
		return
	price_list = frappe.db.get_single_value("Selling Settings", "selling_price_list")
	if problem := price_list_problem(price_list, doc.company):
		frappe.msgprint(problem, title=_("Selling prices were not changed"), indicator="orange")
		return
	reprice(items, costs, price_list)


def received_costs(doc):
	"""`{item_code: cost}`: company currency, per stock unit, with the charges of the valuation. A free row is told by
	its purchase rate: it can still carry a part of the charges as its cost. Several rows of an item: the last one."""
	return {
		row.item_code: flt(row.valuation_rate)
		for row in doc.items
		if flt(row.qty) and flt(row.base_net_rate) and not row.is_free_item and flt(row.valuation_rate) > 0
	}


def marked_up_items(item_codes):
	if not item_codes:
		return []
	items = frappe.get_all(
		"Item",
		filters={"name": ["in", list(item_codes)]},
		fields=["name", "stock_uom", "item_group.markup_percent as markup"],
	)
	return [item for item in items if flt(item.markup) > 0]


def price_list_problem(price_list, company):
	if not price_list:
		return _("There is no default price list in Selling Settings.")
	enabled, currency, mode = frappe.db.get_value(
		"Price List", price_list, ["enabled", "currency", "price_vat_mode"]
	)
	if not enabled:
		return _("Price List {0} is disabled.").format(escape_html(price_list))
	if currency != frappe.get_cached_value("Company", company, "default_currency"):
		return _("The currency of Price List {0} is not the currency of the company.").format(
			escape_html(price_list)
		)
	if not mode:
		return not_set_message(price_list)


def reprice(items, costs, price_list):
	today = getdate()
	precision = rate_precision(frappe.db.get_value("Price List", price_list, "currency"))
	rows = {}
	for row in frappe.get_all(
		"Item Price",
		filters={"price_list": price_list, "item_code": ["in", [item.name for item in items]]},
		fields=[
			"name",
			"item_code",
			"uom",
			"valid_from",
			"valid_upto",
			"customer",
			"supplier",
			"batch_no",
			"packing_unit",
		],
	):
		rows.setdefault(row.item_code, []).append(row)

	changed, with_others, failed = 0, [], []
	for item in items:
		price = flt(costs[item.name] * (1 + flt(item.markup) / 100), precision)
		if not price:
			continue  # a cost below the smallest coin
		current, others = split_prices(rows.get(item.name, []), item.stock_uom, today)
		if others:
			with_others.append(item.name)
		frappe.db.savepoint("markup")
		try:
			changed += set_price(current, item, price_list, price)
		except frappe.ValidationError as error:
			frappe.db.rollback(save_point="markup")
			frappe.clear_last_message()
			failed.append(f"{escape_html(item.name)}: {strip_html(str(error))}")

	lines = [_("Selling prices changed: {0}.").format(changed)]
	if with_others:
		lines.append(
			_(
				"These items also have a price for another unit or from a later date, it was not changed: {0}."
			).format(names(with_others))
		)
	if failed:
		lines.append(_("The price was not changed:") + "<br>" + "<br>".join(failed))
	frappe.msgprint(
		"<br>".join(lines),
		title=_("Selling prices"),
		indicator="orange" if with_others or failed else "green",
	)


def set_price(current, item, price_list, price):
	"""Writes the price through the document, so its history and hooks work; True when it changed."""
	if current:
		doc = frappe.get_doc("Item Price", current.name)
		if flt(doc.price_list_rate) == price:
			return False
		doc.price_list_rate = price
	else:
		doc = frappe.new_doc("Item Price")
		doc.update(
			{
				"price_list": price_list,
				"item_code": item.name,
				"uom": item.stock_uom,
				"price_list_rate": price,
				"valid_from": getdate(),
			}
		)
	doc.save(ignore_permissions=True)
	return True
