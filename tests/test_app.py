import json

from foss_price_tags import hooks
from foss_price_tags.setup.fields import custom_fields
from tests.strings import PACKAGE


def load(kind, name):
	return json.loads((PACKAGE / "price_tags" / kind / name / f"{name}.json").read_text(encoding="utf-8"))


def test_the_app_needs_erpnext_only():
	assert hooks.required_apps == ["erpnext"]


def test_the_choice_of_the_price_list_is_empty_until_somebody_makes_it():
	(field,) = custom_fields()["Price List"]
	assert field["options"].split("\n") == ["", "With VAT", "Without VAT"]
	assert "default" not in field


def test_a_label_print_stores_no_price():
	fields = {field["fieldname"] for field in load("doctype", "label_print_item")["fields"]}
	assert fields == {"item_code", "item_name", "barcode", "uom", "qty"}


def test_the_print_formats_name_their_paper_and_chromium():
	pages = {"price_tag_65x37": "size: A4", "label_58x40": "size: 58mm 40mm"}
	for name, size in pages.items():
		print_format = load("print_format", name)
		assert size in print_format["css"] and print_format["pdf_generator"] == "chrome"
		assert (PACKAGE / "price_tags" / "print_format" / name / f"{name}.html").exists()
	assert load("doctype", "label_print")["default_print_format"] == "Price Tag 65x37"
