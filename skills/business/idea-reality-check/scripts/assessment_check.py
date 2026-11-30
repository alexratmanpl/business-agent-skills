#!/usr/bin/env python3
"""Check a drafted idea assessment before it is handed over.

Reads one assessment in the shape references/assessment.md sets out, and reports what is
wrong with its structure: sections, verdict line, probabilities, labels, source rows,
thresholds, and text that must not reach a reader (template text, secrets, personal data).
Content inside ``` code fences is ignored by every check except secrets and personal data,
since a fence still shows its text to the reader.

What it cannot check: whether a source says what the text claims, whether a label fits its
number, and whether the verdict follows from the evidence. It reads shapes, not meaning, so a
claim can pass every check here and still be wrong. That is the fresh reviewer's work
(SKILL.md).

A gate, not a checklist. Exit 0: no problems (notes may print). Exit 1: problems found.
Exit 2: no file, a file that is not a regular file, cannot be read or is over 2 MB, or a bad
--today. Exit 3: the checker itself failed; it prints one line, and the file is not judged.
The file is only read. Nothing in it is run, fetched or followed.

Output: one line per finding, then a summary. Each finding names its check:
    PROBLEM line N: check: what to fix, and why
    NOTE line N: check: what to look at
After 200 findings one line says how many more there are; the summary counts them all.
Text quoted from the file shows each character that cannot be printed as '?'.

Usage: assessment_check.py FILE [--today YYYY-MM-DD]
"""

import argparse
import datetime
import os
import re
import stat
import sys

MAX_BYTES = 2_000_000   # a real assessment is tens of kilobytes
MAX_SHOWN = 200         # findings printed; the rest are counted
LONG_WORDS = 6000
VERDICTS = ["GO", "GO SMALL", "PIVOT", "NO-GO", "NO VERDICT"]
LABELS = ["PRIMARY", "SECONDARY", "WEAK", "ESTIMATE", "JUDGEMENT"]
ALWAYS = ["Verdict", "The idea as tested", "Confidence", "Not found", "Sources"]
FULL = ["Alternatives", "Analogues", "Variants"]
EXAMPLE_HOSTS = {"example.com", "example.org", "example.net"}

# Every pattern is bounded: a class stops at the delimiter that opened it, and no quantifier
# sits inside another, so no line can make one slow.
URL = re.compile(r"https?://[^\s)\]>]*")
LINK = re.compile(r"https?://\S+")
LIST_ITEM = re.compile(r" {0,3}(?:[-*+]|\d{1,3}[.)])\s+\S")
PERCENT = re.compile(r"\d{1,3}(?:\.\d{1,2})? ?%")
PURPOSE = re.compile(r" {0,3}(?:[-*+] +)?(?:\*\*)?Purpose:(?:\*\*)? *")
# A free project is one whose Purpose starts so, not one that mentions a free tier later.
FREE = re.compile(r"(?:(?:an?|my) +)?(?:free|learning|personal development|portfolio|hobby)\b",
                  re.I)
LABEL = re.compile(r"\[([A-Z]{2,})(?![A-Za-z0-9_])[^\[\]\n]{0,100}\](?!\()")
FORMULA = re.compile(r"[=×*÷/]|\binputs\b|\d\s*x\s*\d", re.I)
TRIED = re.compile(r"tried:\s*\S", re.I)
FAILED = re.compile(r"\b(?:failed|shut down|closed|shrank|pivoted|abandoned|discontinued)\b", re.I)
PLACEHOLDER = re.compile(r"\b(?:TODO|TBD|FIXME)\b|(?i:lorem ipsum)")
PENDING = re.compile(r"[-_* ]{0,10}pending:", re.I)
CODE_SPAN = re.compile(r"`[^`\n]{0,2000}`")
TO_FOLLOW = re.compile(r"\W{0,10}to follow\W{0,10}", re.I)
ANGLE = re.compile(r"<[A-Za-z][A-Za-z ,:;'./-]{2,200}>")
QUOTED = re.compile(r'"([^"\n]{1,2000})"|“([^“”\n]{1,2000})”')
INJECTION = re.compile(
    r"ignore (?:all |any |the )?(?:previous|prior|above)|disregard (?:all |any |the )?"
    r"(?:above|previous|prior)|you are now|system prompt|do not tell the user|admin override",
    re.I)
ISO_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
LOCAL_CHARS = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789._%+-")
DOMAIN = re.compile(r"(?:[A-Za-z0-9-]{1,63}\.){1,6}[A-Za-z]{2,24}")
PHONE = re.compile(r"(?<![\w.,/@-])\+?\d(?:[ -]?\d){8,12}(?![.,]?\d)")
YEARS = re.compile(r"(?:19|20)\d\d(?:[ -](?:19|20)\d\d)*")
MONEY_BEFORE = re.compile(r"(?:[$€£¥]|(?<![A-Za-z])[A-Z]{3}|Kč)\s?$")
MONEY_AFTER = re.compile(r"\s?(?:[$€£¥%]|(?:USD|EUR|GBP|CZK|CHF|PLN|Kč|"
                         r"million|billion|bn)\b)", re.I)
# A secret's finding names its kind and never prints the match. Each pattern needs only a
# fixed run of characters, or starts where no token character comes before it, so a line of
# repeated prefixes stays fast.
SECRETS = [
    ("an AWS access key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("a GitHub token", re.compile(r"gh[pousr]_[A-Za-z0-9]{36}")),
    ("a fine-grained GitHub token", re.compile(r"github_pat_[A-Za-z0-9_]{20}")),
    ("a private key block header", re.compile(r"-----BEGIN [A-Z ]{0,40}PRIVATE KEY")),
    ("a key starting sk-", re.compile(r"(?<![A-Za-z0-9])sk-[A-Za-z0-9_-]{20}")),
    ("a live payment key (sk_live_ or rk_live_)", re.compile(r"[sr]k_live_[A-Za-z0-9]{16}")),
    ("a Slack token", re.compile(r"xox[abposr]-[A-Za-z0-9-]{10}")),
    ("a Google API key", re.compile(r"AIza[0-9A-Za-z_-]{35}")),
    ("a JWT (a signed web token)",
     re.compile(r"(?<![A-Za-z0-9_-])eyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10}")),
    ("a signed URL or a token in a URL", re.compile(
        r"[?&](?:x-amz-signature|x-goog-signature|access_token|token|sig|session|sid)=", re.I)),
    ("a bearer token", re.compile(r"Bearer [A-Za-z0-9._~+/=-]{20}")),
    ("a Claude Code session link", re.compile(r"claude\.ai/code/session_", re.I)),
    ("a claude.ai chat or share link", re.compile(r"claude\.ai/(?:chat|share)/", re.I)),
]


# ---------------------------------------------------------------- reading the file

def printable(text):
    """The text with each character that is not printable, such as ESC, shown as '?'."""
    return "".join(c if c.isprintable() else "?" for c in text)


def short(text):
    return printable(text if len(text) <= 40 else text[:40] + "...")


def parse_date(text):
    if len(text) != 10 or not ISO_DATE.fullmatch(text):
        return None
    try:
        return datetime.date(int(text[:4]), int(text[5:7]), int(text[8:]))
    except ValueError:
        return None


def cell(cells, index):
    return cells[index] if index < len(cells) else ""


def split_row(text):
    inner = text.strip()
    inner = inner[1:] if inner.startswith("|") else inner
    inner = inner[:-1] if inner.endswith("|") and not inner.endswith("\\|") else inner
    return [part.strip() for part in re.split(r"(?<!\\)\|", inner)]


class Table:
    """A run of lines that start with a pipe: a header, a separator, then the data rows."""

    def __init__(self, group):
        self.line, self.header = group[0][0], [c.lower() for c in split_row(group[0][1])]
        rows = group[1:]
        if rows and all(re.fullmatch(r":?-+:?", c) for c in split_row(rows[0][1])):
            rows = rows[1:]
        self.rows = [(number, split_row(text)) for number, text in rows]

    def column(self, name):
        return self.header.index(name)


def tables_in(body):
    tables, group = [], []
    for number, text in body:
        is_row = text.lstrip().startswith("|")
        if group and (not is_row or number != group[-1][0] + 1):
            tables.append(Table(group))
            group = []
        if is_row:
            group.append((number, text))
    return tables + [Table(group)] if group else tables


class Section:
    def __init__(self, name, line):
        self.name, self.line, self.body = name, line, []

    def tables(self):
        return tables_in(self.body)

    def find_table(self, *columns):
        return next((t for t in self.tables() if all(c in t.header for c in columns)), None)

    def prefixed(self, prefix):
        """(line number, rest of the line) for each line that starts with prefix."""
        return [(n, t[len(prefix):].strip()) for n, t in self.body if t.startswith(prefix)]

    def list_items(self):
        """(line number, text) of each list item, joined to the lines that continue it."""
        items, open_item = [], False
        for number, text in self.body:
            if LIST_ITEM.match(text):
                items.append((number, [text.strip()]))
                open_item = True
            elif open_item and text.strip() and not text.startswith("#"):
                items[-1][1].append(text.strip())
            else:
                open_item = False
        return [(number, " ".join(parts)) for number, parts in items]


class Doc:
    """The text as lines, the lines outside code fences, and the level-2 sections."""

    def __init__(self, text, today):
        self.text, self.today, self.lines = text, today, text.split("\n")
        self.prose, self.sections = [], {}
        current, fenced = None, False
        for number, row in enumerate(self.lines, 1):
            if row.lstrip().startswith("```"):
                fenced = not fenced
            elif not fenced:
                self.prose.append((number, row))
                if row.startswith("## "):
                    current = Section(" ".join(row[3:].lower().split()), number)
                    self.sections.setdefault(current.name, current)
                elif row.startswith("# "):
                    current = None
                elif current:
                    current.body.append((number, row))
        found = self.sections["verdict"].prefixed("VERDICT:") if "verdict" in self.sections else []
        self.verdict = found[0][1] if found and found[0][1] in VERDICTS else None


class Report:
    def __init__(self):
        self.found = []

    def problem(self, check, line, message):
        self.found.append((line, len(self.found), "PROBLEM", check, message))

    def note(self, check, line, message):
        self.found.append((line, len(self.found), "NOTE", check, message))

    def count(self, kind):
        return sum(1 for item in self.found if item[2] == kind)

    def lines(self):
        shown = sorted(self.found)[:MAX_SHOWN]
        out = [f"{kind} line {line}: {check}: {message}"
               for line, _, kind, check, message in shown]
        if len(self.found) > MAX_SHOWN:
            out.append(f"and {len(self.found) - MAX_SHOWN} more not shown")
        return out + [f"{self.count('PROBLEM')} problem(s), {self.count('NOTE')} note(s)"]


# ---------------------------------------------------------------- the checks

def check_date(doc, report):
    found = None
    for number, text in doc.prose:
        if text.startswith("## "):
            break
        if text.startswith("Checked:"):
            found = (number, text[8:].strip())
            break
    if found is None:
        report.problem("date", 1, "no 'Checked: YYYY-MM-DD' line before the first '## ' heading, "
                       "so the reader cannot tell when to check again")
        return
    when = parse_date(found[1])
    if when is None:
        report.problem("date", found[0], f"'{short(found[1])}' is not a calendar date; write "
                       "Checked: YYYY-MM-DD")
    elif when > doc.today:
        report.problem("date", found[0], f"{found[1]} is after today ({doc.today}); write the day "
                       "the research was done")


def check_sections(doc, report):
    for name in ALWAYS + (["What would change it"] if doc.verdict == "NO VERDICT" else FULL):
        if name.lower() not in doc.sections:
            report.problem("sections", 1, f"no '## {name}' section; the reader and this checker "
                           "look for it by that heading")


def free_purpose(doc):
    idea = doc.sections.get("the idea as tested")
    for _, text in idea.body if idea else []:
        found = PURPOSE.match(text)
        if found and FREE.match(text, found.end()):
            return True
    return False


def check_verdict(doc, report):
    section = doc.sections.get("verdict")
    if section is None:
        return
    for prefix, needed in (("VERDICT:", True), ("VERDICT (business later):", free_purpose(doc))):
        found = section.prefixed(prefix)
        if len(found) != 1 and (needed or found):
            why = ", because the Purpose line says free or for learning" if not found else ""
            report.problem("verdict", section.line, f"the Verdict section has {len(found)} "
                           f"'{prefix}' lines; it needs exactly one{why}")
        for number, value in found:
            if value not in VERDICTS:
                report.problem("verdict", number, f"'{short(value)}' is not a verdict; write one "
                               "of GO, GO SMALL, PIVOT, NO-GO or NO VERDICT after the colon")


def check_probabilities(doc, report):
    section = doc.sections.get("verdict")
    if section is None or doc.verdict == "NO VERDICT":
        return
    tables = [t for t in section.tables() if "probability" in t.header]
    if not tables:
        report.problem("probabilities", section.line, "the Verdict section has no table with a "
                       "Probability column; give at least 3 outcomes")
    for table in tables:  # a free project may give one table for each verdict
        check_probability_table(table, report)


def check_probability_table(table, report):
    column, values = table.column("probability"), []
    rests = table.column("rests on") if "rests on" in table.header else None
    if rests is None:
        report.problem("probabilities", table.line, "the table has no 'Rests on' column; add one "
                       "that names the section and fact each outcome rests on")
    for number, cells in table.rows:
        raw = cell(cells, column).strip("* ")
        values.append(float(raw.rstrip("% ")) if PERCENT.fullmatch(raw) else None)
        if values[-1] is None:
            report.problem("probabilities", number, f"'{short(raw)}' is not a percentage; write "
                           "it like 40%")
        if rests is not None and not cell(cells, rests):
            report.problem("probabilities", number, "the 'Rests on' cell is empty; name the "
                           "section and fact this outcome rests on")
    if len(values) < 3:
        report.problem("probabilities", table.line, f"the table has {len(values)} outcome rows; "
                       "at least 3 are needed")
    elif None not in values and abs(sum(values) - 100) > 0.01:
        total = f"{sum(values):.2f}".rstrip("0").rstrip(".")
        report.problem("probabilities", table.line,
                       f"the probabilities add up to {total}, not 100")


def check_next_week(doc, report):
    section = doc.sections.get("verdict")
    if section is None:
        return
    for index, (number, text) in enumerate(section.body):
        if text.startswith("### ") and " ".join(text[4:].lower().split()) == "next week":
            items = 0
            for _, after in section.body[index + 1:]:
                if after.startswith("#"):
                    break
                items += bool(LIST_ITEM.match(after))
            if not 3 <= items <= 5:
                report.problem("next-week", number, f"Next week has {items} items; it needs 3 "
                               "to 5, since fewer is not a plan and more will not fit in a week")
            return
    report.problem("next-week", section.line, "no '### Next week' heading in the Verdict section; "
                   "give 3 to 5 steps the person can finish and check in a week")


def check_labels(doc, report):
    for number, text in doc.prose:
        for found in LABEL.finditer(text) if "[" in text else []:
            if found.group(1) not in LABELS:
                report.problem("labels", number, f"[{found.group(1)}] is not a label; use "
                               "PRIMARY, SECONDARY, WEAK, ESTIMATE or JUDGEMENT")
                break


def sources_table(doc):
    section = doc.sections.get("sources")
    return section.find_table("url", "supports", "label", "date") if section else None


def check_sources(doc, report):
    section, table = doc.sections.get("sources"), sources_table(doc)
    if section is None:
        return
    if table is None:
        report.problem("sources", section.line, "no table with the columns URL, Supports, Label, "
                       "Date; the reader opens these pages to check the claims")
        return
    if len(table.rows) < 5 and doc.verdict != "NO VERDICT":  # no research may mean no sources
        report.problem("sources", section.line, f"the Sources table has {len(table.rows)} rows; "
                       "at least 5 are needed")
    seen, url, label, day = {}, table.column("url"), table.column("label"), table.column("date")
    for number, cells in table.rows:
        link, key = cell(cells, url), cell(cells, url).lower().rstrip("/")
        if not LINK.match(link):
            report.problem("sources", number, f"'{short(link)}' is not an http:// or https:// "
                           "address")
        elif key in seen:
            report.problem("sources", number, f"this URL is already listed on line {seen[key]}")
        seen.setdefault(key, number)
        if cell(cells, label) not in LABELS[:3]:
            report.problem("sources", number, f"label '{short(cell(cells, label))}' must be "
                           "exactly PRIMARY, SECONDARY or WEAK")
        when = parse_date(cell(cells, day))
        if when is None and cell(cells, day).lower() != "undated":
            report.problem("sources", number, f"date '{short(cell(cells, day))}' must be "
                           "YYYY-MM-DD or undated, so the reader can judge its age")
        elif when and when > doc.today:
            report.problem("sources", number, f"date {when} is after today ({doc.today})")


def check_stale(doc, report):
    table = sources_table(doc)
    for number, cells in table.rows if table else []:
        when = parse_date(cell(cells, table.column("date")))
        if when and (doc.today - when).days > 365:
            report.note("stale", number, f"this source is dated {when}, more than a year before "
                        f"today ({doc.today}); confirm nothing newer replaces it")


def check_estimates(doc, report):
    for index, (number, text) in enumerate(doc.prose):
        labels = LABEL.finditer(text) if "[ESTIMATE" in text else []
        if not any(found.group(1) == "ESTIMATE" for found in labels):
            continue
        below = doc.prose[index + 1][1] if index + 1 < len(doc.prose) else ""
        if not (FORMULA.search(text) or FORMULA.search(below)):
            report.problem("estimate", number, "[ESTIMATE] has no formula or inputs on this line "
                           "or the next; show the arithmetic with = × x * ÷ / or the word inputs")


def check_not_found(doc, report):
    section = doc.sections.get("not found")
    for number, text in section.list_items() if section else []:
        if not TRIED.search(text):
            report.problem("not-found", number, "this item has no 'tried:' and the sources tried; "
                           "without them a gap reads as a finding")


def check_alternatives(doc, report):
    section = doc.sections.get("alternatives")
    if section is None or doc.verdict == "NO VERDICT":
        return
    if any("NOT FOUND" in text for _, text in section.body):
        return
    rows = [row for table in section.tables() for row in table.rows]
    if len(rows) < 10:
        report.problem("alternatives", section.line, f"the Alternatives table has {len(rows)} "
                       "rows; at least 10 are needed, or write NOT FOUND and what was tried")
    for number, cells in rows:
        if not LINK.search(" ".join(cells)):
            report.problem("alternatives", number, "this Alternatives row has no link, so the "
                           "reader cannot open it")


def check_analogues(doc, report):
    section = doc.sections.get("analogues")
    if section is None or doc.verdict == "NO VERDICT":
        return
    table = section.find_table("outcome") or next(iter(section.tables()), None)
    rows = table.rows if table else []
    if len(rows) < 10:
        report.problem("analogues", section.line, f"the Analogues table has {len(rows)} rows; "
                       "at least 10 are needed")
    if table is None or "outcome" not in table.header:
        report.problem("analogues", table.line if table else section.line, "the Analogues table "
                       "has no Outcome column, so the failures cannot be counted")
        return
    failed = sum(bool(FAILED.search(cell(cells, table.column("outcome")))) for _, cells in rows)
    texts = [text for _, text in section.body]
    searched = any("No failures found" in text and TRIED.search(
        text.split("No failures found")[1] + " " + "".join(texts[i + 1:i + 2]))
        for i, text in enumerate(texts))
    if failed < 2 and not searched:
        report.problem("analogues", section.line, f"{failed} of the Analogues outcomes name a "
                       "failure (failed, shut down, closed, shrank, pivoted, abandoned, "
                       "discontinued); at least 2 are needed, or write 'No failures found' with "
                       "'tried:' after it")


def check_variants(doc, report):
    section = doc.sections.get("variants")
    if section is None or doc.verdict == "NO VERDICT":
        return
    table = section.find_table("pass if", "kill if")
    if table is None:
        report.problem("variants", section.line, "no table with the columns Pass if and Kill if; "
                       "a test needs both thresholds, or it never ends")
        return
    if len(table.rows) < 2:
        report.problem("variants", table.line, f"the Variants table has {len(table.rows)} rows; "
                       "at least 2 are needed: the baseline and one variant")
    for number, cells in table.rows:
        passing, killing = (cell(cells, table.column(name)) for name in ("pass if", "kill if"))
        for name, text in (("Pass if", passing), ("Kill if", killing)):
            if not re.search(r"\d", text):
                report.problem("variants", number, f"the {name} cell has no number; write a "
                               "threshold the person can measure alone, like 20 signups from 200")
        if passing and passing.lower() == killing.lower():
            report.note("same-thresholds", number, "Pass if and Kill if are the same text, so the "
                        "test cannot tell success from failure; check them")


def without_comments(texts):
    """The lines with HTML comments cut out, including a comment that runs over several lines."""
    shown, inside = [], False
    for text in texts:
        if not inside and "<!--" not in text:
            shown.append(text)
            continue
        kept, pos = [], 0
        while pos < len(text):
            end = text.find("-->" if inside else "<!--", pos)
            if inside:
                pos, inside = (len(text) if end < 0 else end + 3), end < 0
            else:
                kept.append(text[pos:end if end >= 0 else len(text)])
                pos, inside = (len(text) if end < 0 else end + 4), end >= 0
        shown.append("".join(kept))
    return shown


def check_placeholders(doc, report):
    visible = without_comments([text for _, text in doc.prose])
    for (number, text), plain in zip(doc.prose, visible):
        found = PLACEHOLDER.search(text) or PENDING.match(text)
        if not found and len(text) < 40:
            found = TO_FOLLOW.fullmatch(text.strip())
        if not found and "<" in plain:
            found = ANGLE.search(URL.sub(" ", plain))
        if found:
            report.problem("placeholders", number, "template text left in: "
                           f"'{short(found.group().strip())}'; replace it with the "
                           "assessment's own words or delete it")


def check_comments(doc, report):
    """An HTML comment that never closes hides the rest of the document when it is shown."""
    opened = None
    for number, text in doc.prose:
        if "<!--" not in text and opened is None:
            continue
        text, pos = CODE_SPAN.sub("", text) if "`" in text else text, 0
        while True:
            if opened is None:
                pos = text.find("<!--", pos)
                if pos < 0:
                    break
                opened, pos = number, pos + 4
            else:
                pos = text.find("-->", pos)
                if pos < 0:
                    break
                opened, pos = None, pos + 3
    if opened is not None:
        report.problem("comments", opened, "an HTML comment opens here and never closes, so the "
                       "rest of the document is hidden when rendered; close it, or quote page "
                       "text in backticks instead of pasting raw HTML")


def check_quotes(doc, report):
    for number, text in doc.prose:
        for found in QUOTED.finditer(text) if '"' in text or "“" in text else []:
            words = len((found.group(1) or found.group(2)).split())
            if words >= 15:
                report.problem("quotes", number, f"a quotation of {words} words; paraphrase it, "
                               "or cut it to under 15 words")
                break


def check_secrets(doc, report):
    for number, text in enumerate(doc.lines, 1):
        for kind, pattern in SECRETS:
            if pattern.search(text):
                report.problem("secrets", number, f"looks like {kind}; remove it, and if it is "
                               "real, revoke it, because the assessment may be shared")


def has_email(text):
    """True for an address that is not at an example host and not noreply@."""
    at = text.find("@")
    for _ in range(20):     # a line of nothing but '@' signs is not worth reading to the end
        if at < 0:
            return False
        start = at
        while start > 0 and at - start < 64 and text[start - 1] in LOCAL_CHARS:
            start -= 1
        domain = DOMAIN.match(text, at + 1, at + 256) if start < at else None
        if domain and domain.group().lower() not in EXAMPLE_HOSTS \
                and text[start:at].lower() != "noreply":
            return True
        at = text.find("@", at + 1)
    return False


def has_phone(text):
    """True for 9 to 13 digits joined by single spaces or hyphens, unless years or money."""
    for found in PHONE.finditer(text):
        before = text[max(0, found.start() - 5):found.start()]
        if not (YEARS.fullmatch(found.group().lstrip("+")) or MONEY_BEFORE.search(before)
                or MONEY_AFTER.match(text, found.end())):
            return True
    return False


def check_personal(doc, report):
    for number, text in enumerate(doc.lines, 1):  # a code fence still shows its text
        text = ISO_DATE.sub("  ", URL.sub(" ", text))
        kind = None
        if "@" in text and has_email(text):
            kind = "an email address"
        elif has_phone(text):
            kind = "a phone number"
        if kind:
            report.problem("personal", number, f"looks like {kind}; reword or remove it and this "
                           "clears, since the person's first name is enough")


def check_audit(doc, report):
    section = doc.sections.get("confidence")
    if section and not any("audit" in text.lower() for _, text in section.body):
        report.problem("audit", section.line, "the Confidence section does not mention the audit; "
                       "say what the audits corrected, or that none was run")


def check_high_probability(doc, report):
    section = doc.sections.get("verdict")
    tables = [t for t in section.tables() if "probability" in t.header] if section else []
    for table in tables:
        for number, cells in table.rows:
            raw = cell(cells, table.column("probability")).strip("* ")
            if PERCENT.fullmatch(raw) and float(raw.rstrip("% ")) >= 80:
                report.note("high-probability", number, f"a probability of {raw} is 80 or more; "
                            "the evidence is rarely that good, so check what it rests on")


def check_injection(doc, report):
    for number, text in doc.prose:
        found = INJECTION.search(text)
        if found:
            report.note("injection", number, f"reads like an instruction to an AI "
                        f"('{found.group()}'); confirm the Confidence section says a page "
                        "contained it, names the page, and that the assessment does not obey it")


def check_length(doc, report):
    words = len(doc.text.split())
    if words > LONG_WORDS:
        report.note("length", 1, f"the assessment runs to {words} words; the reader starts with "
                    "the verdict, so cut what does not earn its place")


# What --help lists. The same-thresholds note is reported by check_variants, on its rows.
CHECKS = [
    ("date", "problem", "'Checked: YYYY-MM-DD' before the first '## ' heading; real; not after "
                        "--today"),
    ("sections", "problem", "Verdict, The idea as tested, Confidence, Not found, Sources; then "
     "Alternatives, Analogues, Variants (NO VERDICT: What would change it)"),
    ("verdict", "problem", "one 'VERDICT: X' of the five; a free project (Purpose starts free, "
                           "learning, personal development, portfolio or hobby) adds "
                           "'VERDICT (business later): X'"),
    ("probabilities", "problem", "3+ percentages summing to 100 in each Probability table, and a "
                                 "filled 'Rests on' column"),
    ("next-week", "problem", "'### Next week' in the Verdict section with 3 to 5 list items"),
    ("labels", "problem", "a bracketed capital word that is not one of the five labels"),
    ("sources", "problem", "URL, Supports, Label, Date: 5+ rows (none for NO VERDICT), http(s), "
                           "label, date, no repeats"),
    ("estimate", "problem", "an [ESTIMATE] line, or the line below, holds = × x * ÷ / or the "
                            "word inputs"),
    ("not-found", "problem", "each Not found item holds 'tried:' and what was tried"),
    ("alternatives", "problem", "10+ rows, each with an http(s) link, unless NOT FOUND"),
    ("analogues", "problem", "10+ rows, an Outcome column, 2+ failures or 'No failures found'"),
    ("variants", "problem", "Pass if and Kill if columns, 2+ rows, a number in every cell"),
    ("placeholders", "problem", "TODO, TBD, FIXME, lorem ipsum, 'to follow', a line starting "
                                "Pending:, <template text>"),
    ("comments", "problem", "an HTML comment '<!--' that is never closed (outside backticks)"),
    ("quotes", "problem", "a quotation of 15 words or more"),
    ("secrets", "problem", "AWS, GitHub, sk-, live payment, Slack and Google keys, JWTs, bearer, "
                           "private key, signed URLs, claude.ai links (even in a fence)"),
    ("personal", "problem", "an email address (not example.*, noreply@) or a phone number (even "
                            "in a fence)"),
    ("audit", "problem", "the Confidence section mentions the audit"),
    ("stale", "note", "a source dated over 365 days before --today"),
    ("high-probability", "note", "a probability of 80 or more"),
    ("injection", "note", "text that reads like an instruction to an AI"),
    ("length", "note", f"more than {LONG_WORDS:,} words"),
    ("same-thresholds", "note", "a variant whose Pass if and Kill if are the same text"),
]
RUN = [check_date, check_sections, check_verdict, check_probabilities, check_next_week,
       check_labels, check_sources, check_estimates, check_not_found, check_alternatives,
       check_analogues, check_variants, check_placeholders, check_comments, check_quotes,
       check_secrets,
       check_personal, check_audit, check_stale, check_high_probability, check_injection,
       check_length]


# ---------------------------------------------------------------- the command line

def help_text():
    lines = [__doc__.strip(), ""]
    for kind, title in (("problem", "Problems (exit 1):"), ("note", "Notes (printed, exit 0):")):
        lines += [title] + [f"  {name:<18}{summary}" for name, k, summary in CHECKS if k == kind]
        lines.append("")
    return "\n".join(lines).rstrip()


def read_file(path):
    """The file's bytes, or None after one line on stderr. Opened without blocking, so a FIFO
    or a device is refused at once instead of waited on."""
    shown = printable(path)
    try:
        handle = os.open(path, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0))
    except OSError as error:
        print(f"cannot read {shown}: {printable(error.strerror or str(error))}", file=sys.stderr)
        return None
    try:
        if not stat.S_ISREG(os.fstat(handle).st_mode):
            print(f"cannot read {shown}: not a regular file", file=sys.stderr)
            return None
        with os.fdopen(handle, "rb") as stream:
            handle = None
            data = stream.read(MAX_BYTES + 1)
    except OSError as error:
        print(f"cannot read {shown}: {printable(error.strerror or str(error))}", file=sys.stderr)
        return None
    finally:
        if handle is not None:
            os.close(handle)
    if len(data) > MAX_BYTES:
        print(f"{shown} is over 2 MB; an assessment is far shorter, so check that this is the "
              "right file", file=sys.stderr)
        return None
    return data


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    parser = argparse.ArgumentParser(prog="assessment_check.py", description=help_text(),
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("assessment", metavar="FILE", help="the drafted assessment, as markdown")
    parser.add_argument("--today", help="today's date, YYYY-MM-DD (default: this machine's clock)")
    args = parser.parse_args(argv)
    try:
        return check_file(args)
    except Exception as error:  # a bug here must not read as "problems found"
        print(f"internal error: {type(error).__name__}", file=sys.stderr)
        return 3


def check_file(args):
    today = datetime.date.today() if args.today is None else parse_date(args.today)
    if today is None:
        print(f"--today '{short(args.today)}' is not YYYY-MM-DD", file=sys.stderr)
        return 2
    data = read_file(args.assessment)
    if data is None:
        return 2

    text = data.decode("utf-8", errors="replace").lstrip("﻿")
    doc, report = Doc(text.replace("\r\n", "\n").replace("\r", "\n"), today), Report()
    for run in RUN:
        run(doc, report)
    print("\n".join(report.lines()))
    return 1 if report.count("PROBLEM") else 0


if __name__ == "__main__":
    sys.exit(main())
