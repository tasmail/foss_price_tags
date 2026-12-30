// "Print Labels" on a saved Item and on a submitted receipt of goods: opens a new Label Print.
// Loaded with each of the three forms; a button with the same label is added once.
for (const doctype of ["Item", "Purchase Receipt", "Purchase Invoice"]) {
	frappe.ui.form.on(doctype, {
		refresh(frm) {
			const { doc } = frm;
			const ready =
				doctype === "Item"
					? !frm.is_new() && !doc.has_variants
					: doc.docstatus === 1 &&
					  !doc.is_return &&
					  (doctype === "Purchase Receipt" || doc.update_stock);
			if (!ready || !frappe.model.can_create("Label Print")) {
				return;
			}
			frm.add_custom_button(__("Print Labels"), () =>
				frappe.call({
					method: "foss_price_tags.labels.make_label_print",
					args: { doctype, names: [doc.name] },
					freeze: true,
					callback({ message }) {
						frappe.model.sync(message);
						frappe.set_route("Form", message.doctype, message.name);
					},
				})
			);
		},
	});
}
