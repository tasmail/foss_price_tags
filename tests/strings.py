"""Every user-visible source string of the app: DocType and Print Format names, labels, descriptions and Select options,
the custom fields and the `_()` and `__()` strings of the Python, HTML and JavaScript files."""

import ast
import csv
import json
import re
from pathlib import Path

from foss_price_tags import hooks
from foss_price_tags.setup.fields import custom_fields

PACKAGE = Path(__file__).resolve().parent.parent / "foss_price_tags"
CALL = re.compile(r"""\b_?_\(\s*(["'])((?:(?!\1)[^\\]|\\.)*)\1""", re.DOTALL)


def _meta_strings(fields):
	found = set()
	for field in fields:
		found |= {field.get("label", ""), field.get("description", "")}
		if field["fieldtype"] == "Select":
			found |= set(field["options"].split("\n"))
	return found


def all_strings():
	found = {hooks.app_title, "Price Tags"}
	for path in PACKAGE.glob("price_tags/*/*/*.json"):
		meta = json.loads(path.read_text(encoding="utf-8"))
		found |= {meta["name"]} | _meta_strings(meta.get("fields", []))
	for fields in custom_fields().values():
		found |= _meta_strings(fields)
	for path in PACKAGE.rglob("*.py"):
		for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
			if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "_":
				found |= {arg.value for arg in node.args if isinstance(arg, ast.Constant)}
	for path in [*PACKAGE.rglob("*.js"), *PACKAGE.rglob("*.html")]:
		found |= {match[2] for match in CALL.finditer(path.read_text(encoding="utf-8"))}
	return found - {""}


def table(language):
	with open(PACKAGE / "translations" / f"{language}.csv", encoding="utf-8", newline="") as handle:
		return {row[0]: row[1] for row in csv.reader(handle) if row}
