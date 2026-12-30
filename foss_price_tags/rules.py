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


def vat_rates(sales_taxes, item_taxes, adds_item_taxes):
	"""The percents that a sale adds to a price without VAT, one per tax row, or None when that is not certain.

	`sales_taxes`: the rows of the company's default Sales Taxes and Charges Template. `item_taxes`: `{account: rate or
	NOT_APPLICABLE}` of the item's Item Tax Template. As on a sale, the item's rate replaces that of the row with the same
	account. `adds_item_taxes`: the Accounts Setting that makes the sales form add a row for an account of the item that the
	template lacks; other sales do not add it, so such an account makes the VAT uncertain."""
	if not sales_taxes:
		return None
	if any(tax.charge_type != "On Net Total" or tax.included_in_print_rate for tax in sales_taxes):
		return None
	item_taxes = {
		account: 0 if rate == NOT_APPLICABLE else rate for account, rate in (item_taxes or {}).items()
	}
	accounts = {tax.account_head for tax in sales_taxes}
	if adds_item_taxes and any(rate for account, rate in item_taxes.items() if account not in accounts):
		return None
	return [item_taxes.get(tax.account_head, tax.rate) for tax in sales_taxes]
