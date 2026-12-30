import frappe

from foss_price_tags.setup import install
from foss_price_tags.setup.fields import custom_fields


def installed():
	return {
		(doctype, field["fieldname"])
		for doctype, fields in custom_fields().items()
		for field in fields
		if frappe.db.exists("Custom Field", {"dt": doctype, "fieldname": field["fieldname"]})
	}


def test_uninstall_removes_the_fields_and_migrate_brings_them_back():
	assert len(installed()) == 2
	install.before_uninstall()
	assert installed() == set()
	install.sync()
	assert len(installed()) == 2


def test_the_print_formats_are_installed_and_the_tag_is_the_default():
	assert set(frappe.get_all("Print Format", {"doc_type": "Label Print"}, pluck="name")) == {
		"Price Tag 65x37",
		"Label 58x40",
	}
	assert frappe.get_meta("Label Print").default_print_format == "Price Tag 65x37"
