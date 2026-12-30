from datetime import date
from types import SimpleNamespace

import pytest

from foss_price_tags.rules import split_prices, vat_percent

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


def test_with_a_default_sales_template_the_item_replaces_its_rate():
	assert vat_percent([tax()], None) == 20
	assert vat_percent([tax()], {"VAT": 7}) == 7
	assert vat_percent([tax()], {"VAT": 0}) == 0
	assert vat_percent([tax()], {"VAT": "N/A"}) == 0
	assert vat_percent([tax()], {"Input VAT": 7}) == 20  # an account the sale does not have
	assert vat_percent([tax(), tax("Levy", 5)], {"VAT": 7}) == 12


def test_a_default_template_that_is_not_a_percent_on_top_says_nothing():
	assert vat_percent([tax(included=1)], {"VAT": 20}) is None
	assert vat_percent([tax(), tax("Freight", 0, "Actual")], {"VAT": 20}) is None


def test_without_a_default_template_the_item_needs_one_rate():
	assert vat_percent([], {"VAT": 20}) == 20
	assert vat_percent([], {"VAT": 20, "Input VAT": 20}) == 20
	assert vat_percent([], {"VAT": 0}) == 0
	assert vat_percent([], {"VAT": 20, "Reduced": 7}) is None
	assert vat_percent([], {}) is None
	assert vat_percent([], None) is None
