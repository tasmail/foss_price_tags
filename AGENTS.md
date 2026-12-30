# AGENTS.md

Rules for AI coding agents and humans working in this repository. The app covers the label printing of item 17 and item 19 of
`docs/roadmap-ukraine-gaps.md` in `tasmail/erpnext-infra`; the rules of that repository's `AGENTS.md` apply here too.

## Scope

Price tags and labels from one small document (`Label Print`), and selling prices from the purchase cost by a markup per Item
Group. Everything else is standard ERPNext: Item Price, Price List, Item Tax Template, Print Format. No warehouse cells, no
barcode generation, no raw printer commands, no price rounding rules. Do not add a feature, a setting, a DocType or a label size
without the owner's word.

## How work is done

A plan and its independent review, a branch and a pull request, a review of the exact head. Merge, release and deploy only on
the owner's command. Nothing is pushed to `main`; check a PR with `gh pr view <n> --json state,headRefName` before touching
it, and never reuse a merged or closed branch.

## Rules

- **English everywhere** in the repository. No AI attribution, no `Co-Authored-By`, no session links, no model names.
- **A wrong price is the worst fault.** When the app cannot tell the price a buyer pays, it prints nothing and says why.
- A receipt of goods is never blocked by repricing.
- **Nothing client-specific**, and no code from the Odoo modules (`foss-extra-addons`).
- The README does not claim more than the code does.

## Code conventions

- Frappe and ERPNext v16, flit, Python `>=3.10`; `dependencies = []` in `pyproject.toml`. **Tabs**, line length 110 (`ruff`).
- Commit messages: one imperative English sentence without a prefix, one logical change per commit.
- `rules.py` holds the choice of the price row and of the VAT percent without importing Frappe.
- Every visible text has a Ukrainian, a German and a Russian row in `foss_price_tags/translations/`, unless Frappe or ERPNext
  already translate it: then it has none (`tests/test_translations.py`, `tests/integration/test_translations.py`).
