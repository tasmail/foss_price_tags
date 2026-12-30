# foss_price_tags

Price Tags and Markup («Цінники та націнка»): a Frappe/ERPNext v16 app that sets selling prices from the purchase cost
when goods are received, and prints price tags and barcode labels.

## How the prices of a price list are stored

The field **Prices are stored** of a Price List decides what the app may do with it:

| Value | Markup | Price on a tag or label |
| --- | --- | --- |
| empty (the default) | nothing is repriced | nothing is printed; a message asks to choose |
| With VAT | price = cost x (1 + markup), so the markup must cover VAT | the price as it is |
| Without VAT | price = cost x (1 + markup) | the price plus the VAT of the item |

Sales from a list "With VAT" need a tax template with "Is this Tax included in Basic Rate" ticked; the app does not check
the template of each sale. A seller who does not pay VAT chooses "With VAT".

**The VAT of an item** ("Without VAT" only) is what a sale of one piece to a buyer without special conditions adds: the rates of
the company's default Sales Taxes and Charges Template, each replaced by the rate that the Item Tax Template of the item (its
own, else that of its Item Group or the nearest parent group) gives for the same account. Each tax is rounded on its own, as on an
invoice.

Where a sale could charge anything else, **nothing of the document is printed** and the items are named:

- the company has no default sales template, or it has a tax that is included in the rate or is not a percent of the net total;
- the item's template names an account that the sales template lacks, with a rate, while "Automatically add Taxes and Charges from
  Item Tax Template" is on in Accounts Settings (the sales form then adds that tax too, other sales do not);
- the item's template depends on the price of the item (minimum and maximum net rate);
- a Tax Rule for every customer, or an enabled POS Profile with this price list or without one, has another sales template, or the
  POS Profile has a tax category.

A price list "Without VAT" in another currency than the company's is refused too.

A tag knows no buyer: taxes and prices of particular customers (a Tax Rule, a tax category, a customer's price) and discounts of
Pricing Rules are not on it. The rule holds for sales made in the sales forms of ERPNext and in a POS: taxes changed by hand, and
taxes that another program or connector sets, or leaves out, in the sales it makes, are its own.

## Markup

- **Markup, %** is a field of the Item Group. Empty or 0: the group is never repriced. The parent group's markup is not used.
- On submit of a Purchase Receipt, or of a Purchase Invoice with "Update Stock", the price in the default price list of
  Selling Settings becomes the cost plus the markup, rounded to the currency. The cost is the valuation rate of the row: per
  stock unit, in the company currency, with the charges that belong to the valuation.
- The price that a sale without a customer reads today is changed, or made when there is none. Prices of a customer, a batch
  or a packing unit, prices with an end date, and older ones stay. Prices for another unit (Box) and from a later date stay
  too, and the message names their items. While a price with an end date is the newer one, a sale and a tag still read it.
- Returns, internal transfers, free rows and rows with a zero rate change nothing.
- The price goes down as well as up. With several rows of an item the last one wins. Cancelling a receipt does not bring the
  old price back.
- The receipt is submitted whatever happens to the prices: a disabled price list, one in another currency or a duplicate
  Item Price is a message.
- Not covered: a cost that changes after the receipt (a Landed Cost Voucher, a Purchase Invoice at another rate).

## Tags and labels

- **Label Print** holds a price list, a company and rows of an item and a quantity of labels (at most 2,000 a document).
  "Print Labels" makes one from an Item, from items selected in the list, or from a submitted receipt (one label per stock
  unit). "Set Quantity" sets one number in all rows.
- The price is read when the document is printed and is not stored in it.
- Two print formats: **Price Tag 65x37** (21 on an A4 sheet: name, code, price, unit, date, a line for a signature) and
  **Label 58x40** (one per page of a roll: name, code, price, barcode). An item without a current price gets no price tag (the
  page names it) and a label without a price.
- The barcode is the item's first one that is not for another unit: EAN-13 when it is one, else Code 128. Frappe draws it in the
  browser, so the PDF needs Chromium on the server; both formats are set to it.

How to check it on a test site: `docs/qa-test.md`.

## Development

Frappe and ERPNext v16. Unit tests need no bench: `pip install ruff==0.17.3 pytest==9.2.0`, then `ruff check . && ruff
format --check . && pytest`. `tests/integration` runs in CI on a real bench; on your own throwaway site:
`PRICE_TAGS_SITE=<site> PRICE_TAGS_SITES_PATH=<bench>/sites python -m pytest apps/foss_price_tags/tests/integration` from
the `sites` folder. CI checks the HTML of the print formats, not the PDF. Rules for contributors: `AGENTS.md`.

## Licence

Copyright (c) 2026 Andrii Tkachenko. Licensed under the GNU AGPL-3.0-or-later. See `LICENSE`.
No code is copied from other projects; of the earlier Odoo modules of FOSS-On-Line only the rules are reused.
