// The Item list action "Print Labels": one label per selected item, in a new Label Print.
// Another app's `onload` of the Item list keeps working: this one is chained, not replaced.
frappe.listview_settings["Item"] = frappe.listview_settings["Item"] || {};
(function (settings) {
	const previous = settings.onload;
	settings.onload = function (listview) {
		if (previous) {
			previous.call(this, listview);
		}
		if (!frappe.model.can_create("Label Print")) {
			return;
		}
		listview.page.add_actions_menu_item(__("Print Labels"), () =>
			frappe.call({
				method: "foss_price_tags.labels.make_label_print",
				args: { doctype: "Item", names: listview.get_checked_items(true) },
				freeze: true,
				callback({ message }) {
					frappe.model.sync(message);
					frappe.set_route("Form", message.doctype, message.name);
				},
			})
		);
	};
})(frappe.listview_settings["Item"]);
