app_name = "foss_price_tags"
app_title = "Price Tags and Markup"
app_publisher = "Andrii Tkachenko"
app_description = (
	"Price tags and barcode labels, selling prices from the purchase cost by a markup, for ERPNext"
)
app_email = "foss@foss.ua"
app_license = "AGPL-3.0-or-later"

required_apps = ["erpnext"]

after_install = "foss_price_tags.setup.install.sync"
after_migrate = "foss_price_tags.setup.install.sync"
before_uninstall = "foss_price_tags.setup.install.before_uninstall"

# A receipt of goods sets the selling prices of the items whose Item Group has a markup.
doc_events = {
	"Purchase Receipt": {"on_submit": "foss_price_tags.markup.on_submit"},
	"Purchase Invoice": {"on_submit": "foss_price_tags.markup.on_submit"},
}

# The button "Print Labels" of the three forms and the action of the Item list.
doctype_js = {
	"Item": "public/js/print_labels.js",
	"Purchase Receipt": "public/js/print_labels.js",
	"Purchase Invoice": "public/js/print_labels.js",
}
doctype_list_js = {"Item": "public/js/item_list.js"}
