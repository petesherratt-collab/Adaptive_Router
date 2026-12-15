"""Read a Monzo statement exported as PDF into rows, locally.

    python monzo_pdf.py MONZO.pdf --out real_tasks/private/monzo.csv

The PDF is Monzo's full export printed as a wide table, one transaction per
"tx_..." ID. It has no running balance to reconcile against, so each
transaction is read twice: from ``pdftotext -layout`` text (one block per ID)
and from pdfplumber's table cells. The two readings must agree on the count
and, row by row, on time, type, category and amount; disagreements are
reported and the command fails. Output uses the Monzo full-export column names,
so ``ask_statement.load_statement`` reads it. No model is used. Output goes to
``real_tasks/private/`` (git-ignored) and never into the repository.
"""

from __future__ import annotations

import argparse
import csv
import re
import subprocess
import sys
import unicodedata

TX = re.compile(r"(?m)^\f?(tx_\w+)[ \t]*$")
HEAD = re.compile(r"(\d{2})/(\d{2})/(\d{4})\s+(\d{2}:\d{2}:\d{2})\s+")
AMOUNT = re.compile(r"(?<![\w.])(-?\d[\d,]*(?:\.\d+)?) GBP")
TYPES = ("Card payment", "Faster payment", "Pot transfer", "Bacs (Direct Credit)", "Direct Debit",
         "Monzo-to-Monzo", "Account interest", "overdraft", "Bacs")
CATEGORIES = ("Eating out", "Entertainment", "Groceries", "Transport", "Transfers", "Savings", "General",
              "Shopping", "Bills", "Holidays", "Income", "Personal care", "Family", "Charity", "Expenses",
              "Finances", "Gifts", "Cash")
FIELDS = ["Transaction ID", "Date", "Time", "Type", "Name", "Category", "Amount"]


def plain(text):
    """Drop emoji and other symbols, and collapse whitespace."""
    kept = "".join(c for c in text if unicodedata.category(c) not in ("So", "Sk", "Mn", "Cf", "Co", "Cs"))
    return " ".join(kept.split())


def parse_text(text):
    """Rows in the Monzo full-export columns, plus ``problems`` as ``(transaction_id, reason)``."""
    parts = TX.split(text)
    rows, problems = [], []
    for txid, body in zip(parts[1::2], parts[2::2]):
        head, amount = HEAD.search(body), AMOUNT.search(body)
        if not head or not amount or amount.start() < head.end():
            problems.append((txid, "no date, time or amount"))
            continue
        day, month, year, time = head.groups()
        middle = plain(body[head.end():amount.start()])
        kind = next((t for t in sorted(TYPES, key=len, reverse=True) if middle.startswith(t)), "")
        rest = middle[len(kind):].strip()
        found = max(((m.start(), m.end(), c) for c in CATEGORIES
                     for m in re.finditer(rf"(?<!\w){re.escape(c)}(?!\w)", rest)), default=None)
        category = found[2] if found else ""
        # a wrapped name can print partly after the category: keep both parts
        name = " ".join((rest[:found[0]] + " " + rest[found[1]:]).split()) if found else rest
        if not kind or not category:
            problems.append((txid, f"unknown type or category in {middle!r}"))
        rows.append({"Transaction ID": txid, "Date": f"{day}/{month}/{year}", "Time": time, "Type": kind,
                     "Name": name or kind, "Category": category, "Amount": amount.group(1).replace(",", "")})
    return rows, problems


def table_cells(path):
    """pdfplumber's reading: ``(time, type, category, amount)`` per row, or None if pdfplumber is missing."""
    try:
        import pdfplumber
    except ImportError:
        return None
    cells = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            for table in page.extract_tables():
                for row in table:
                    if row[0] == "Transaction ID":
                        continue
                    cells.append(tuple(plain(c or "") for c in (row[2], row[3], row[6], row[7])))
    return cells


def cross_check(rows, cells):
    """Disagreements between the text reading and the table reading, as ``(row_number, text, table)``."""
    if len(rows) != len(cells):
        return [(0, f"{len(rows)} rows", f"{len(cells)} rows")]
    problems = []
    for n, (row, (time, kind, category, amount)) in enumerate(zip(rows, cells), 1):
        mine = (row["Time"], row["Type"], row["Category"], float(row["Amount"]))
        # the table's time cell can pick up a stray letter from the crowded date cell
        theirs_ok = (time.endswith(row["Time"]) and row["Type"].startswith(kind) and category == row["Category"]
                     and abs(float(amount.replace(",", "") or "nan") - mine[3]) < 0.005)
        if not theirs_ok:
            problems.append((n, mine, (time, kind, category, amount)))
    return problems


SEARCH_HEAD = re.compile(r"^\s*ID\s+Created\s+Title\s+Subtitle\s+Amount\s+Currency\s+Categories", re.M)
WHEN = re.compile(r"(\d{2}/\d{2}/\d{2}), (\d{1,2}:\d{2})")
SEARCH_AMOUNT = re.compile(r"(?<![\w.])(-?\d[\d,]*(?:\.\d+)?) GBP\s+([a-z_]+)")
SEARCH_FIELDS = ["ID", "Created", "Title", "Subtitle", "Amount", "Currency", "Categories"]


def parse_search_text(text):
    """Monzo's search export printed as PDF (ID, Created, Title, Subtitle, Amount, Currency,
    Categories; titles cut short by the column): ``(rows, problems)``, one row per ID with
    ``Created``, ``Amount`` and ``Categories`` from the text."""
    # the cut-short ID can run straight into the date ("tx_0000AbC31/07/26")
    blocks = [b.strip("\f \n") for b in re.split(r"(?m)^(?=\f?[ \t]*tx_)", text)]
    rows, problems = [], []
    for block in (b for b in blocks if b.startswith("tx_")):
        when, amount = WHEN.search(block), SEARCH_AMOUNT.search(block)
        txid = block[:when.start()].strip() if when else block.split()[0]
        if not when or not amount:
            problems.append((txid, "no time or amount"))
            continue
        rows.append({"ID": txid, "Created": f"{when.group(1)}, {when.group(2)}",
                     "Amount": amount.group(1).replace(",", ""), "Categories": amount.group(2)})
    return rows, problems


def search_cells(path):
    """pdfplumber's reading of the search export: rows of the seven cells, or None."""
    try:
        import pdfplumber
    except ImportError:
        return None
    cells = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            for table in page.extract_tables():
                cells += [[c or "" for c in row] for row in table if row and row[0] != "ID"]
    return cells


def search_rows(text_rows, cells):
    """Join the two readings row by row: time, amount and category must agree; the title
    and subtitle come from the table cells. Returns ``(rows, disagreements)``."""
    if len(text_rows) != len(cells):
        return [], [(0, f"{len(text_rows)} rows", f"{len(cells)} rows")]
    rows, problems = [], []
    for n, (mine, cell) in enumerate(zip(text_rows, cells), 1):
        # a cut-short cell can spill a letter or two into the next one ("r -1.75")
        when = WHEN.search(" ".join(cell[:2]))
        numbers = re.findall(r"-?\d[\d,]*(?:\.\d+)?", cell[4])
        words = plain(cell[6]).split()
        same = (when and f"{when.group(1)}, {when.group(2)}" == mine["Created"] and numbers
                and abs(float(numbers[-1].replace(",", "")) - float(mine["Amount"])) < 0.005
                and words and words[-1] == mine["Categories"])
        if not same:
            problems.append((n, mine, cell[1:2] + cell[4:7]))
        rows.append({**mine, "Title": plain(cell[2]), "Subtitle": plain(cell[3]), "Currency": "GBP"})
    return rows, problems


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("pdf")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    text = subprocess.run(["pdftotext", "-layout", args.pdf, "-"], capture_output=True, text=True,
                          check=True).stdout
    if SEARCH_HEAD.search(text):  # the search export: no cross-check without pdfplumber
        text_rows, problems = parse_search_text(text)
        cells = search_cells(args.pdf)
        if cells is None:
            print("the search export needs pdfplumber for its titles", file=sys.stderr)
            return 1
        rows, disagreements = search_rows(text_rows, cells)
        with open(args.out, "w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, SEARCH_FIELDS)
            writer.writeheader()
            writer.writerows(rows)
        print(f"search export: {len(rows)} rows; {len(problems)} unreadable; cross-checked against the "
              f"table cells: {len(disagreements)} disagreements", file=sys.stderr)
        for item in (problems + disagreements)[:10]:
            print("  ", item, file=sys.stderr)
        return 1 if problems or disagreements or not rows else 0
    rows, problems = parse_text(text)
    cells = table_cells(args.pdf)
    disagreements = [] if cells is None else cross_check(rows, cells)
    with open(args.out, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    check = "not cross-checked (pdfplumber missing)" if cells is None else \
        f"cross-checked against the table cells: {len(disagreements)} disagreements"
    print(f"{len(rows)} rows, {rows[0]['Date'] if rows else '?'} .. {rows[-1]['Date'] if rows else '?'}; "
          f"{len(problems)} unreadable; {check}", file=sys.stderr)
    for item in (problems + disagreements)[:10]:
        print("  ", item, file=sys.stderr)
    return 1 if problems or disagreements else 0


if __name__ == "__main__":
    sys.exit(main())
