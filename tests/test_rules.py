from datetime import date
from types import SimpleNamespace

import pytest

from foss_price_tags.rules import split_prices, vat_rates

TODAY = date(2026, 12, 30)


def price(name, **values):
	fields = ("uom", "valid_from", "valid_upto", "customer", "supplier", "batch_no", "packing_unit")
	return SimpleNamespace(name=name, **{**dict.fromkeys(fields), **values})


def split(*rows):
	current, others = split_prices(rows, "Nos", TODAY)
	return current and current.name, [row.name for row in others]


def test_the_newest_general_price_is_the_current_one():
	old = price("old", uom="Nos", valid_from=date(2026, 1, 1))
	new = price("new", uom="Nos", valid_from=TODAY)
	undated = price("undated", uom="Nos")
	assert split(old, new, undated) == ("new", [])
	assert split(undated, old) == ("old", [])


def test_the_row_with_a_unit_goes_before_the_one_without():
	assert split(price("empty"), price("unit", uom="Nos")) == ("unit", [])
	assert split(price("empty")) == ("empty", [])


def test_prices_for_another_unit_and_from_a_later_day_are_named_not_changed():
	rows = price("box", uom="Box"), price("tomorrow", uom="Nos", valid_from=date(2026, 12, 31))
	assert split(*rows) == (None, ["box", "tomorrow"])


@pytest.mark.parametrize(
	"special",
	[
		{"customer": "A"},
		{"supplier": "B"},
		{"batch_no": "C"},
		{"packing_unit": 6},
		{"valid_upto": date(2027, 1, 1)},
	],
)
def test_special_prices_are_left_alone(special):
	assert split(price("special", uom="Nos", valid_from=TODAY, **special)) == (None, [])


def tax(account="VAT", rate=20, charge_type="On Net Total", included=0):
	return SimpleNamespace(
		account_head=account, rate=rate, charge_type=charge_type, included_in_print_rate=included
	)


def rates(sales_taxes, item_taxes, adds_item_taxes=1):
	return vat_rates(sales_taxes, item_taxes, adds_item_taxes)


def test_the_item_replaces_the_rate_of_the_sales_template():
	assert rates([tax()], None) == [20]
	assert rates([tax()], {"VAT": 7}) == [7]
	assert rates([tax()], {"VAT": 0}) == [0]
	assert rates([tax()], {"VAT": "N/A"}) == [0]
	assert rates([tax(), tax("Levy", 5)], {"VAT": 7}) == [7, 5]


def test_an_account_the_sales_template_lacks_makes_the_vat_uncertain():
	assert rates([tax()], {"VAT7": 7}) is None
	assert rates([tax()], {"VAT": 7, "Input VAT": 7}) is None
	assert rates([tax()], {"VAT": 7, "Input VAT": 0, "Other": "N/A"}) == [7]
	# no sale adds a row for it when the setting is off
	assert rates([tax()], {"VAT7": 7}, adds_item_taxes=0) == [20]


def test_a_sales_template_that_is_not_a_percent_on_top_says_nothing():
	assert rates([tax(included=1)], {"VAT": 20}) is None
	assert rates([tax(), tax("Freight", 0, "Actual")], {"VAT": 20}) is None


def test_without_a_sales_template_the_vat_is_uncertain():
	assert rates([], {"VAT": 20}) is None
	assert rates([], None) is None
