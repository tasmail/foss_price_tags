"""Repricing on a receipt of goods."""

import frappe
import pytest
from frappe.utils import add_days, getdate, today

from tests.integration.conftest import (
	COMPANY,
	GROUP,
	ITEM,
	OTHER,
	PRICE_LIST,
	account,
	item_price,
	messages,
	prices,
	rate,
	receipt,
	set_markup,
	set_mode,
)


@pytest.fixture(autouse=True)
def markup():
	set_markup(56)


def test_a_box_gives_the_price_of_a_piece():
	receipt({"qty": 2, "uom": "Box", "conversion_factor": 12, "rate": 1200})
	assert prices() == [156]
	row = frappe.get_last_doc("Item Price", {"item_code": ITEM, "price_list": PRICE_LIST})
	assert (row.uom, row.valid_from) == ("Nos", getdate())
	assert "Selling prices changed: 1." in messages()


@pytest.mark.parametrize("mode", ["With VAT", "Without VAT"])
def test_the_markup_is_applied_to_the_cost_as_is_in_both_ways_of_storing(mode):
	set_mode(mode)
	receipt()
	assert prices() == [156]


def test_the_cost_is_in_the_company_currency():
	receipt({"rate": 10}, currency="USD", conversion_rate=40)
	assert prices() == [624]


def test_a_valuation_charge_is_in_the_cost_and_vat_is_not():
	charge = {"account_head": account("PT Freight"), "description": "Freight", "add_deduct_tax": "Add"}
	receipt(
		taxes=[
			{**charge, "charge_type": "Actual", "category": "Valuation and Total", "tax_amount": 10},
			{**charge, "charge_type": "On Net Total", "category": "Total", "rate": 20},
		]
	)
	assert prices() == [171.6]


def test_the_price_goes_down_too_and_the_last_row_of_an_item_wins():
	name = item_price(999)
	receipt({"rate": 100}, {"rate": 50})
	assert rate(name) == 78


@pytest.mark.parametrize("percent", [0, None])
def test_a_group_without_a_markup_is_never_repriced(percent):
	set_markup(percent or 0)
	name = item_price(200)
	receipt()
	assert rate(name) == 200 and prices() == [200]
	assert messages() == ""


def test_a_markup_cannot_be_negative():
	group = frappe.get_doc("Item Group", GROUP)
	group.markup_percent = -5
	with pytest.raises(frappe.NonNegativeError):
		group.save()


def test_a_free_row_with_a_share_of_the_charges_changes_nothing():
	charge = {
		"account_head": account("PT Freight"),
		"description": "Freight",
		"add_deduct_tax": "Add",
		"charge_type": "Actual",
		"category": "Valuation and Total",
		"tax_amount": 10,
	}
	doc = receipt({"rate": 0}, taxes=[charge])
	assert doc.items[0].valuation_rate > 0
	assert prices() == []


def test_a_return_and_an_internal_transfer_change_nothing():
	from erpnext.stock.doctype.purchase_receipt.purchase_receipt import make_purchase_return

	from foss_price_tags.markup import on_submit

	doc = receipt()
	name = frappe.db.get_value("Item Price", {"item_code": ITEM, "price_list": PRICE_LIST})
	frappe.db.set_value("Item Price", name, "price_list_rate", 500)
	back = make_purchase_return(doc.name)
	back.insert().submit()
	assert rate(name) == 500
	doc.is_internal_supplier, doc.represents_company = 1, COMPANY
	on_submit(doc)
	assert rate(name) == 500


def test_a_purchase_invoice_only_when_it_updates_the_stock():
	receipt(doctype="Purchase Invoice", update_stock=0)
	assert prices() == []
	receipt(doctype="Purchase Invoice", update_stock=1)
	assert prices() == [156]


def test_the_row_a_sale_reads_is_changed_and_the_others_stay():
	old = item_price(1, valid_from=add_days(today(), -30))
	current = item_price(2)
	customer = frappe.get_doc(
		{"doctype": "Customer", "customer_name": "PT Test Customer", "customer_type": "Individual"}
	).insert()
	stay = {
		old: 1,
		item_price(3, customer=customer.name): 3,
		item_price(4, valid_from=today(), valid_upto=today()): 4,
		item_price(5, valid_from=add_days(today(), 5)): 5,
		item_price(6, uom="Box"): 6,
	}
	receipt()
	assert rate(current) == 156
	assert {name: rate(name) for name in stay} == stay
	assert f"was not changed: {ITEM}." in messages()


def test_a_price_without_a_unit_is_general():
	name = item_price(1)
	frappe.db.set_value("Item Price", name, "uom", None)
	receipt()
	assert rate(name) == 156 and prices() == [156]


def test_the_price_with_a_unit_goes_before_the_one_without():
	name = item_price(1)
	frappe.db.set_value("Item Price", name, "uom", None)
	with_unit = item_price(2)
	receipt()
	assert (rate(name), rate(with_unit)) == (1, 156)


@pytest.mark.parametrize(
	("change", "message"),
	[
		({"price_vat_mode": ""}, "whether its prices are stored with VAT or without VAT"),
		({"enabled": 0}, "is disabled"),
		({"currency": "USD"}, "is not the currency of the company"),
	],
)
def test_a_price_list_that_cannot_be_used_is_a_message_and_the_receipt_is_submitted(change, message):
	name = item_price(200)
	frappe.db.set_value("Price List", PRICE_LIST, change)
	assert receipt().docstatus == 1
	assert rate(name) == 200
	assert message in messages()


def test_no_default_price_list_is_a_message():
	frappe.db.set_single_value("Selling Settings", "selling_price_list", None)
	assert receipt().docstatus == 1
	assert "no default price list" in messages() and prices() == []


def test_a_price_that_cannot_be_saved_is_named_and_the_others_change():
	name = item_price(1)
	twin = item_price(2, valid_from=today())
	frappe.db.set_value("Item Price", twin, "valid_from", add_days(today(), -10))
	doc = receipt({}, {"item_code": OTHER})
	assert doc.docstatus == 1
	assert {rate(name), rate(twin)} == {1, 2} and prices(OTHER) == [156]
	assert f"The price was not changed:<br>{ITEM}: Item Price appears multiple times" in messages()


def test_a_user_without_rights_on_item_price():
	email = "pt-test-stock@example.com"
	if not frappe.db.exists("User", email):
		frappe.get_doc(
			{"doctype": "User", "email": email, "first_name": "PT", "send_welcome_email": 0}
		).insert().add_roles("Stock User")
	frappe.set_user(email)
	assert not frappe.has_permission("Item Price", "write")
	receipt()
	frappe.set_user("Administrator")
	assert prices() == [156]
