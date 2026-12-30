frappe.ui.form.on("Label Print", {
	refresh(frm) {
		frm.add_custom_button(__("Set Quantity"), () =>
			frappe.prompt(
				{ fieldname: "qty", fieldtype: "Int", label: __("Quantity"), reqd: 1, default: 1 },
				({ qty }) => {
					frm.doc.items.forEach((row) => frappe.model.set_value(row.doctype, row.name, "qty", qty));
				},
				__("Set Quantity")
			)
		);
	},
});
