"""Every visible text of the app is translated into Ukrainian, German and Russian, by the app or by the standard
catalogues. The app only fills gaps: a text Frappe or ERPNext already translate is in `STANDARD` and never in our files
(checked against the real catalogues in `tests/integration/test_translations.py`)."""

import re

import pytest

from tests.strings import all_strings, table

LANGUAGES = ["uk", "de", "ru"]
# Translated by Frappe and ERPNext in the three languages.
STANDARD = {
	"Barcode",
	"Code",
	"Item Code",
	"Item Name",
	"Items",
	"Price List",
	"Quantity",
	"Set Quantity",
	"Signature",
	"UOM",
}
# A generic word of every ERPNext screen that the site's translation app covers; never repeated here.
PLATFORM = {"Company"}


@pytest.mark.parametrize("language", LANGUAGES)
def test_every_text_is_translated_and_nothing_else_is(language):
	ours = table(language)
	assert set(ours) == all_strings() - STANDARD - PLATFORM
	assert all(value.strip() for value in ours.values())


@pytest.mark.parametrize("language", LANGUAGES)
def test_the_placeholders_are_kept(language):
	for key, value in table(language).items():
		assert sorted(re.findall(r"{\d}", key)) == sorted(re.findall(r"{\d}", value)), key
