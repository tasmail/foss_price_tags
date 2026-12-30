"""The custom fields of the app, as plain data (no Frappe import)."""

WITH_VAT = "With VAT"
WITHOUT_VAT = "Without VAT"


def custom_fields():
	return {
		"Price List": [
			{
				"fieldname": "price_vat_mode",
				"fieldtype": "Select",
				"label": "Prices are stored",
				"options": f"\n{WITH_VAT}\n{WITHOUT_VAT}",
				"insert_after": "currency",
				"depends_on": "selling",
				"description": (
					"For price tags and the markup of Item Groups; while empty, no price is printed or changed. "
					"With VAT: a tag shows the price as it is; sales from this list need a tax template with "
					"the tax included in the rate. Without VAT: a tag shows the price plus the VAT of the item. "
					"A seller who does not pay VAT chooses With VAT."
				),
			},
		],
		"Item Group": [
			{
				"fieldname": "markup_percent",
				"fieldtype": "Percent",
				"label": "Markup, %",
				"non_negative": 1,
				"insert_after": "is_group",
				"description": (
					"On a receipt of goods, the price in the default selling price list becomes the purchase cost "
					"plus this markup. Empty or 0: the prices of this group are not changed. If the price list "
					"holds prices with VAT, the markup must cover VAT too: 30% on top and then 20% of VAT are 56%."
				),
			},
		],
	}
