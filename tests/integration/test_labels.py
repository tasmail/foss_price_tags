"""Label Print, its prices and the two print formats."""

import re

import frappe
import pytest
from frappe.utils import add_days, today

from foss_price_tags.labels import make_label_print
from foss_price_tags.price_tags.doctype.label_print.label_print import MAX_LABELS, barcode_format
from tests.integration.conftest import (
	ABBR,
	COMPANY,
	EAN,
	GROUP,
	ITEM,
	OTHER,
	PRICE_LIST,
	account,
	default_sales_template,
	give_tax,
	item_price,
	item_tax_template,
	receipt,
	set_mode,
)

TAG = "Price Tag 65x37"
LABEL = "Label 58x40"


def label_print(**quantities):
	return frappe.get_doc(
		{
			"doctype": "Label Print",
			"company": COMPANY,
			"selling_price_list": PRICE_LIST,
			"items": [{"item_code": code, "qty": qty} for code, qty in (quantities or {ITEM: 1}).items()],
		}
	).insert()


def html(doc, print_format):
	return frappe.get_print("Label Print", doc.name, print_format)


def price_of(doc, item=ITEM):
	doc.before_print()
	return next(label["price"] for label in doc.labels if label["item_code"] == item)


def test_labels_of_items_and_the_defaults():
	doc = make_label_print("Item", frappe.as_json([ITEM, OTHER]))
	assert doc.is_new() and doc.selling_price_list == PRICE_LIST
	assert [(row.item_code, row.uom, row.qty) for row in doc.items] == [(ITEM, "Nos", 1), (OTHER, "Nos", 1)]
	assert [row.barcode for row in doc.items] == [EAN, None]  # not the barcode of the box


@pytest.mark.parametrize("doctype", ["Purchase Receipt", "Purchase Invoice"])
def test_labels_of_a_receipt_are_stock_units_rounded_up(doctype):
	frappe.db.set_value("UOM", "Nos", "must_be_whole_number", 0)
	source = receipt(
		{"qty": 1, "uom": "Box", "conversion_factor": 12},
		{"qty": 1, "uom": "Box", "conversion_factor": 0.5},
		doctype=doctype,
		update_stock=1,
	)
	doc = make_label_print(doctype, [source.name])
	assert doc.company == COMPANY
	assert [(row.item_code, row.qty) for row in doc.items] == [(ITEM, 13)]
	doc.insert()


def test_only_the_sources_and_only_with_rights():
	with pytest.raises(frappe.ValidationError):
		make_label_print("Sales Order", ["X"])
	with pytest.raises(frappe.ValidationError):
		make_label_print("Item", [])
	frappe.set_user("Guest")
	with pytest.raises(frappe.PermissionError):
		make_label_print("Item", [ITEM])


def test_the_limits_of_a_document():
	with pytest.raises(frappe.ValidationError, match="at most 2000"):
		label_print(**{ITEM: MAX_LABELS, OTHER: 1})
	with pytest.raises(frappe.ValidationError, match="at least 1"):
		label_print(**{ITEM: 0})
	frappe.db.set_value("Price List", PRICE_LIST, "selling", 0)
	with pytest.raises(frappe.ValidationError, match="selling price list"):
		label_print()


def test_the_price_is_read_when_printing_and_a_later_one_is_not_printed():
	name = item_price(100)
	item_price(300, valid_from=add_days(today(), 1))
	doc = label_print()
	assert "100.00" in price_of(doc)
	frappe.db.set_value("Item Price", name, "price_list_rate", 150)
	assert "150.00" in price_of(doc) and "150.00" in html(doc, TAG)


@pytest.mark.parametrize("print_format", [TAG, LABEL])
def test_no_price_is_printed_until_the_way_of_storing_is_chosen(print_format):
	item_price(100)
	set_mode("")
	with pytest.raises(frappe.ValidationError, match="with VAT or without VAT"):
		html(label_print(), print_format)


def test_an_item_without_a_price_gets_no_tag_but_gets_a_label():
	item_price(100)
	doc = label_print(**{ITEM: 1, OTHER: 1})
	tag = html(doc, TAG)
	assert "no current price" in tag and OTHER in tag and 'class="price-tag"' not in tag
	assert html(doc, LABEL).count('class="item-label"') == 2


def test_with_vat_the_tag_shows_the_price_as_it_is():
	item_price(100)
	default_sales_template(account())
	assert "100.00" in price_of(label_print())


def test_without_vat_the_rate_of_the_default_template_is_added():
	item_price(99.99)
	set_mode("Without VAT")
	default_sales_template(account())
	assert "119.99" in price_of(label_print())


def test_without_vat_the_item_then_its_group_give_the_rate():
	vat = account()
	item_price(100)
	item_price(100, OTHER)
	set_mode("Without VAT")
	default_sales_template(vat)
	give_tax("Item Group", "All Item Groups", item_tax_template(7, vat))
	give_tax("Item", ITEM, item_tax_template(0, vat))
	doc = label_print(**{ITEM: 1, OTHER: 1})
	assert "100.00" in price_of(doc) and "107.00" in price_of(doc, OTHER)


def invoice_total():
	"""The total of a sale of one piece with the default taxes, which the sales form sets for the company."""
	customer = frappe.get_doc(
		{"doctype": "Customer", "customer_name": "PT Test Buyer", "customer_type": "Individual"}
	).insert()
	invoice = frappe.new_doc("Sales Invoice")
	invoice.update(
		{
			"company": COMPANY,
			"customer": customer.name,
			"currency": "UAH",
			"selling_price_list": PRICE_LIST,
			"items": [{"item_code": ITEM, "qty": 1}],
		}
	)
	invoice.set_missing_values()
	invoice.set_other_charges()
	invoice.insert()
	assert invoice.taxes
	return invoice.grand_total


# 0.33 with 7% and 7%: 0.02 + 0.02, not 0.05
@pytest.mark.parametrize("price", [100, 99.99, 0.33, 1234.57])
@pytest.mark.parametrize("item_rate", [None, 0, 7])
@pytest.mark.parametrize("levy", [None, 7])
def test_the_tag_equals_the_total_of_an_invoice(price, item_rate, levy):
	vat = account()
	item_price(price)
	set_mode("Without VAT")
	template = frappe.get_doc("Sales Taxes and Charges Template", default_sales_template(vat))
	if levy:
		template.append(
			"taxes",
			{
				"charge_type": "On Net Total",
				"account_head": account("PT Levy"),
				"description": "Levy",
				"rate": levy,
			},
		)
		template.save()
	if item_rate is not None:
		give_tax("Item Group", GROUP, item_tax_template(item_rate, vat))
	assert price_of(label_print()) == frappe.utils.fmt_money(invoice_total(), 2, "UAH")


def assert_uncertain(doc):
	with pytest.raises(
		frappe.ValidationError, match=f"not certain what VAT a sale of these items adds: {ITEM}"
	):
		doc.before_print()


@pytest.mark.parametrize("print_format", [TAG, LABEL])
def test_nothing_is_printed_without_a_default_sales_template(print_format):
	item_price(100)
	set_mode("Without VAT")
	give_tax("Item", ITEM, item_tax_template(20, account()))
	with pytest.raises(
		frappe.ValidationError, match=f"not certain what VAT a sale of these items adds: {ITEM}"
	):
		html(label_print(), print_format)


def test_nothing_is_printed_when_the_tax_is_included_in_the_rate():
	item_price(100)
	set_mode("Without VAT")
	default_sales_template(account(), included_in_print_rate=1)
	assert_uncertain(label_print())


def test_an_item_tax_on_another_account_is_uncertain_while_the_sales_form_adds_it():
	item_price(100)
	set_mode("Without VAT")
	default_sales_template(account())
	give_tax("Item", ITEM, item_tax_template(7, account("PT VAT 7")))
	doc = label_print()
	frappe.db.set_single_value("Accounts Settings", "add_taxes_from_item_tax_template", 1)
	assert_uncertain(doc)
	frappe.db.set_single_value("Accounts Settings", "add_taxes_from_item_tax_template", 0)
	frappe.db.set_default("add_taxes_from_item_tax_template", 0)
	assert "120.00" in price_of(doc)
	frappe.db.set_default("add_taxes_from_item_tax_template", 1)
	assert_uncertain(doc)


def test_an_item_tax_that_depends_on_the_price_is_uncertain():
	vat = account()
	item_price(100)
	set_mode("Without VAT")
	default_sales_template(vat)
	item = frappe.get_doc("Item", ITEM)
	item.append(
		"taxes",
		{"item_tax_template": item_tax_template(7, vat), "minimum_net_rate": 50, "maximum_net_rate": 500},
	)
	item.save()
	assert_uncertain(label_print())


def test_a_tax_rule_for_every_customer_with_another_template_is_uncertain():
	vat = account()
	item_price(100)
	set_mode("Without VAT")
	default = default_sales_template(vat)
	doc = label_print()
	other = frappe.copy_doc(frappe.get_doc("Sales Taxes and Charges Template", default))
	other.update({"title": "PT Test Other", "is_default": 0})
	other.insert()
	rule = frappe.get_doc(
		{"doctype": "Tax Rule", "tax_type": "Sales", "company": COMPANY, "sales_tax_template": default}
	).insert()
	assert "120.00" in price_of(doc)
	rule.db_set("sales_tax_template", other.name)
	assert_uncertain(doc)


@pytest.mark.parametrize("price_list", [PRICE_LIST, None])
def test_a_pos_profile_must_charge_the_same_taxes(price_list):
	item_price(100)
	set_mode("Without VAT")
	default = default_sales_template(account())
	doc = label_print()
	profile = frappe.get_doc(
		{
			"doctype": "POS Profile",
			"__newname": "PT Test POS",
			"company": COMPANY,
			"currency": "UAH",
			"warehouse": f"Stores - {ABBR}",
			"taxes_and_charges": default,
		}
	)
	profile.flags.ignore_validate = profile.flags.ignore_mandatory = True
	profile.insert()
	profile.db_set("selling_price_list", price_list)  # insert fills an empty one from the defaults
	assert "120.00" in price_of(doc)
	profile.db_set("taxes_and_charges", None)
	assert_uncertain(doc)
	profile.db_set({"taxes_and_charges": default, "tax_category": "PT Test"})
	assert_uncertain(doc)
	profile.db_set("disabled", 1)
	assert "120.00" in price_of(doc)


def test_without_vat_a_price_list_in_another_currency_is_refused():
	item_price(100)
	set_mode("Without VAT")
	default_sales_template(account())
	frappe.db.set_value("Price List", PRICE_LIST, "currency", "USD")
	with pytest.raises(frappe.ValidationError, match="not the currency of the company"):
		label_print().before_print()


def test_an_unsaved_document_is_checked_before_it_is_printed():
	from frappe.www.printview import get_html_and_style

	def preview(**values):
		doc = {
			"doctype": "Label Print",
			"name": "new-label-print-1",
			"company": COMPANY,
			"selling_price_list": PRICE_LIST,
			"items": [{"doctype": "Label Print Item", "item_code": ITEM, "item_name": "Forged", "qty": 1}],
			**values,
		}
		return get_html_and_style(frappe.as_json(doc), print_format=LABEL)["html"]

	item_price(100)
	assert "100.00" in preview() and "Forged" not in preview()
	with pytest.raises(frappe.ValidationError, match="at most 2000"):
		preview(items=[{"doctype": "Label Print Item", "item_code": ITEM, "qty": MAX_LABELS + 1}])
	frappe.db.set_value("Price List", PRICE_LIST, "selling", 0)
	with pytest.raises(frappe.ValidationError, match="selling price list"):
		preview()


def test_the_kind_of_barcode():
	assert barcode_format(EAN) == "EAN13"
	assert barcode_format("4820000000018") == "CODE128"  # a wrong check digit
	assert barcode_format("PT-1") == "CODE128"
	assert barcode_format("Ящик") is None and barcode_format(None) is None


def test_names_are_escaped_and_the_barcode_is_drawn_by_frappe():
	item_price(100)
	frappe.db.set_value("Item", ITEM, "item_name", "<b>Сир</b> м'який")
	doc = label_print()
	for print_format in (TAG, LABEL):
		page = html(doc, print_format)
		assert "&lt;b&gt;Сир&lt;/b&gt; м&#39;який" in page
	assert f'data-barcode-value="{EAN}"' in page and '"format": "EAN13"' in page


def test_the_sheet_has_21_tags():
	item_price(100)
	sheets = [
		len(re.findall(r'class="price-tag-sheet"', html(label_print(**{ITEM: qty}), TAG))) for qty in (21, 22)
	]
	assert sheets == [1, 2]
