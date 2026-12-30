"""Integration tests: the receipt, the labels and the print formats on a bench with ERPNext.

Run from a bench's `sites` folder: `PRICE_TAGS_SITE=test_site PRICE_TAGS_SITES_PATH=<bench>/sites python -m pytest
apps/foss_price_tags/tests/integration`. They make their own company, items and documents (names start with `PT Test`)
and are meant for a throwaway site.
"""

import os

import frappe
import pytest
from frappe.utils import add_days, today

SITE = os.environ.get("PRICE_TAGS_SITE", "test_site")
SITES_PATH = os.environ.get("PRICE_TAGS_SITES_PATH", ".")
COMPANY = "PT Test Company"
ABBR = "PTT"
GROUP = "PT Test Group"
PRICE_LIST = "PT Test Selling"
SUPPLIER = "PT Test Supplier"
ITEM = "PT-TEST-1"
OTHER = "PT-TEST-2"
EAN = "4820000000017"


@pytest.fixture(scope="session", autouse=True)
def site():
	frappe.init(site=SITE, sites_path=SITES_PATH)
	frappe.connect()
	frappe.set_user("Administrator")
	ensure_world()
	frappe.db.commit()
	yield
	frappe.destroy()


@pytest.fixture(autouse=True)
def clean():
	"""Each test in one transaction that is rolled back."""
	frappe.db._disable_transaction_control += 1
	frappe.local.message_log = []
	yield
	frappe.db._disable_transaction_control -= 1
	frappe.set_user("Administrator")
	frappe.db.rollback()
	frappe.clear_cache()


def make(doctype, name=None, **values):
	if name and frappe.db.exists(doctype, name):
		return frappe.get_doc(doctype, name)
	return frappe.get_doc({"doctype": doctype, **values}).insert()


def ensure_world():
	frappe.db.set_value("Currency", "UAH", "enabled", 1)
	make(
		"Company",
		COMPANY,
		company_name=COMPANY,
		abbr=ABBR,
		default_currency="UAH",
		country="Ukraine",
		chart_of_accounts="Standard",
	)
	make("Item Group", GROUP, item_group_name=GROUP, parent_item_group="All Item Groups")
	make(
		"Price List",
		PRICE_LIST,
		price_list_name=PRICE_LIST,
		currency="UAH",
		selling=1,
		enabled=1,
		price_vat_mode="With VAT",
	)
	make(
		"Supplier",
		SUPPLIER,
		supplier_name=SUPPLIER,
		supplier_group=frappe.db.get_value("Supplier Group", {"is_group": 0}),
	)
	make(
		"Item",
		ITEM,
		item_code=ITEM,
		item_name="Сир твердий",
		item_group=GROUP,
		stock_uom="Nos",
		is_stock_item=1,
		uoms=[{"uom": "Box", "conversion_factor": 12}],
		barcodes=[{"barcode": "PT-BOX-1", "uom": "Box"}, {"barcode": EAN}],
	)
	make("Item", OTHER, item_code=OTHER, item_group=GROUP, stock_uom="Nos", is_stock_item=1)
	frappe.db.set_single_value("Selling Settings", "selling_price_list", PRICE_LIST)
	frappe.db.set_default("selling_price_list", PRICE_LIST)


def set_markup(percent):
	frappe.db.set_value("Item Group", GROUP, "markup_percent", percent)
	frappe.clear_document_cache("Item Group", GROUP)


def set_mode(mode):
	frappe.db.set_value("Price List", PRICE_LIST, "price_vat_mode", mode)


def receipt(*rows, doctype="Purchase Receipt", submit=True, **values):
	doc = frappe.get_doc(
		{
			"doctype": doctype,
			"company": COMPANY,
			"supplier": SUPPLIER,
			"currency": "UAH",
			"conversion_rate": 1,
			"set_warehouse": f"Stores - {ABBR}",
			"items": [{"item_code": ITEM, "qty": 1, "rate": 100, **row} for row in rows or [{}]],
			**values,
		}
	).insert()
	if submit:
		doc.submit()
	return doc


def item_price(rate, item=ITEM, uom="Nos", valid_from=None, **values):
	doc = frappe.get_doc(
		{
			"doctype": "Item Price",
			"price_list": PRICE_LIST,
			"item_code": item,
			"uom": uom,
			"price_list_rate": rate,
			"valid_from": valid_from or add_days(today(), -10),
			**values,
		}
	).insert()
	return doc.name


def rate(name):
	return frappe.db.get_value("Item Price", name, "price_list_rate")


def prices(item=ITEM):
	return frappe.get_all(
		"Item Price",
		filters={"price_list": PRICE_LIST, "item_code": item},
		pluck="price_list_rate",
		order_by="valid_from, creation",
	)


def messages():
	return " ".join(entry["message"] for entry in frappe.local.message_log if entry)


def account(name="VAT"):
	return make(
		"Account",
		f"{name} - {ABBR}",
		account_name=name,
		company=COMPANY,
		parent_account=f"Duties and Taxes - {ABBR}",
		account_type="Tax",
	).name


def item_tax_template(percent, account_head, title=None):
	return make(
		"Item Tax Template",
		title=title or f"PT Test {percent}",
		company=COMPANY,
		taxes=[{"tax_type": account_head, "tax_rate": percent}],
	).name


def give_tax(doctype, name, template):
	doc = frappe.get_doc(doctype, name)
	doc.append("taxes", {"item_tax_template": template})
	doc.save()


def default_sales_template(account_head, percent=20, **row):
	return make(
		"Sales Taxes and Charges Template",
		title="PT Test Sales",
		company=COMPANY,
		is_default=1,
		taxes=[
			{
				"charge_type": "On Net Total",
				"account_head": account_head,
				"description": "VAT",
				"rate": percent,
				**row,
			}
		],
	).name
