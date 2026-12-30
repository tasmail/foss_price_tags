"""The rules of the app as plain functions (no Frappe import)."""

from datetime import date

NOT_APPLICABLE = "N/A"


def split_prices(rows, stock_uom, today):
	"""`(row, others)` of the Item Prices of one item in one price list.

	`row` is the general price a sale in the stock unit reads today, the first in ERPNext's own order: the latest
	"valid from", then the row with a unit before the one without. Prices of a customer, a supplier, a batch or a
	packing unit and prices with an end date are never general. `others` are general prices that a sale reads in
	another unit or from a later day: the caller names them, because they are not changed."""
	current, others = [], []
	for row in rows:
		if row.customer or row.supplier or row.batch_no or row.packing_unit or row.valid_upto:
			continue
		if (row.uom and row.uom != stock_uom) or (row.valid_from and row.valid_from > today):
			others.append(row)
		else:
			current.append(row)
	return max(current, key=lambda row: (row.valid_from or date.min, row.uom or ""), default=None), others


def vat_percent(sales_taxes, item_taxes):
	"""The percent that a sale adds to a price without VAT, or None when it cannot be told.

	`sales_taxes`: the rows of the company's default Sales Taxes and Charges Template (empty: there is none).
	`item_taxes`: `{account: rate or NOT_APPLICABLE}` of the item's Item Tax Template (None: the item has none)."""
	if sales_taxes:
		# as on a sale: the item's template replaces the rate of the accounts it names
		if any(tax.charge_type != "On Net Total" or tax.included_in_print_rate for tax in sales_taxes):
			return None
		rates = [(item_taxes or {}).get(tax.account_head, tax.rate) for tax in sales_taxes]
		return sum(0 if rate == NOT_APPLICABLE else rate for rate in rates)
	# without a default template only the item's own one is left: its rate, if it names a single one
	rates = {0 if rate == NOT_APPLICABLE else rate for rate in (item_taxes or {}).values()}
	return rates.pop() if len(rates) == 1 else None
