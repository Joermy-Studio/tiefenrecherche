import io
import os
import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

FACETTEN = [
    ("A1", "Begriff und Abgrenzung"),
    ("A2", "Geschichte und Entwicklung"),
    ("A3", "Funktionsweise"),
    ("A4", "Akteure"),
    ("A5", "Zahlen und Daten"),
    ("A6", "Kosten und Bezug"),
    ("A7", "Recht und Regeln"),
    ("A8", "Praxis und Anleitung"),
    ("A9", "Erfahrungen"),
    ("A10", "Probleme und Risiken"),
    ("A11", "Kritik und Gegenpositionen"),
    ("A12", "Alternativen und Vergleich"),
    ("A13", "Aktueller Stand"),
    ("A14", "Zukunft"),
    ("A15", "Mythen und Irrtümer"),
    ("A16", "Regionale Unterschiede"),
    ("A17", "Primärquellen"),
    ("A18", "Offene Fragen"),
]

STUFEN = {
    "schnell": {"pages": 10, "queries": 15, "leaves": 8, "streak": 0},
    "standard": {"pages": 30, "queries": 40, "leaves": 15, "streak": 1},
    "tief": {"pages": 60, "queries": 80, "leaves": 30, "streak": 2},
    "erschoepfend": {"pages": 100, "queries": 150, "leaves": 50, "streak": 2},
}

LEAF_STATUS = {"offen", "teilweise", "beantwortet", "umstritten", "luecke"}
FACT_STATUS = {"belegt", "einfach", "umstritten", "erfahrung", "unbelegt"}
READ_STATUS = {"voll", "teilweise", "nein"}
RATINGS = {"A", "B", "C", "D"}

MIN_EFFORT = 5
NEWS_FACTS = 3
MIN_GAP_QUERIES = 5
MIN_LANGUAGE_SHARE = 0.2
MIN_QUERIES_FOR_LANGUAGE_CHECK = 10

LANGUAGE_NAMES = {
    "deutsch": "de", "german": "de", "englisch": "en", "english": "en",
    "franzoesisch": "fr", "french": "fr", "spanisch": "es", "spanish": "es",
    "italienisch": "it", "italian": "it", "japanisch": "ja", "japanese": "ja",
}
GERMAN_WORDS = {
    "der", "die", "das", "und", "oder", "mit", "ohne", "fuer", "von", "zu", "im", "auf", "bei", "aus",
    "ist", "sind", "nicht", "ein", "eine", "wie", "was", "welche", "wann", "warum", "neu", "neue",
    "einrichten", "anleitung", "erfahrungen", "erfahrung", "kosten", "preis", "preise", "vergleich",
    "probleme", "kritik", "gesetz", "urteil", "verordnung", "statistik", "nach", "jahr",
}

DATEIEN = [
    "00-stand.md",
    "01-fragebaum.md",
    "02-suchlog.md",
    "03-quellen.md",
    "04-fakten.md",
    "05-widersprueche.md",
    "06-luecken.md",
    "Bericht.md",
]


def norm(text):
    t = str(text or "").strip().lower()
    for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        t = t.replace(a, b)
    return t.strip("`*_ ")


def split_ids(cell, prefix):
    if prefix == "#":
        return [int(n) for n in re.findall(r"#\s*(\d+)", cell or "")]
    return re.findall(r"\b%s\d+(?:\.\d+)?\b" % re.escape(prefix), cell or "")


def split_cells(line):
    body = line.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|") and not body.endswith("\\|"):
        body = body[:-1]
    cells = re.split(r"(?<!\\)\|", body)
    return [c.replace("\\|", "|").strip() for c in cells]


def is_separator(line):
    return bool(re.match(r"^\s*\|?\s*:?-{3,}", line)) and set(line.strip()) <= set("|-: ")


def parse_tables(text):
    lines = text.splitlines()
    heading = ""
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("## "):
            heading = line[3:].strip()
        if line.lstrip().startswith("|") and i + 1 < len(lines) and is_separator(lines[i + 1]):
            header = [norm(c) for c in split_cells(line)]
            rows = []
            j = i + 2
            while j < len(lines) and lines[j].lstrip().startswith("|"):
                cells = split_cells(lines[j])
                cells += [""] * (len(header) - len(cells))
                rows.append({"_line": j + 1, **dict(zip(header, cells))})
                j += 1
            yield heading, header, rows
            i = j
            continue
        i += 1


def read(folder, name):
    path = os.path.join(folder, name)
    if not os.path.isfile(path):
        return None
    with io.open(path, encoding="utf-8-sig") as f:
        return f.read()


def table_with(text, first_col):
    rows = []
    for _, header, table_rows in parse_tables(text or ""):
        if header and header[0] == norm(first_col):
            rows.extend(table_rows)
    return rows


def language_code(name):
    n = norm(name)
    return LANGUAGE_NAMES.get(n, n.split("-")[0])


def guess_language(query):
    text = str(query or "")
    if re.search(r"[äöüßÄÖÜ]", text):
        return "de"
    words = {norm(w) for w in re.findall(r"[^\W\d_]+", text)}
    return "de" if words & GERMAN_WORDS else "en"


def to_int(value, default=None):
    m = re.search(r"-?\d+", str(value or ""))
    return int(m.group()) if m else default


def normalize_url(url):
    url = (url or "").strip().strip("<>")
    if not url:
        return ""
    parts = urlsplit(url)
    host = parts.netloc.lower()
    if host.startswith("www."):
        host = host[4:]
    query = [(k, v) for k, v in parse_qsl(parts.query) if not k.lower().startswith("utm_")]
    path = parts.path.rstrip("/") or "/"
    return urlunsplit(("", host, path, urlencode(query), ""))


class Ordner:

    def __init__(self, folder):
        self.folder = folder
        self.missing = [n for n in DATEIEN if read(folder, n) is None]
        self.stand_text = read(folder, "00-stand.md") or ""
        self.bericht = read(folder, "Bericht.md") or ""
        self.felder = {norm(r.get("feld")): r.get("wert", "") for r in table_with(self.stand_text, "Feld")}
        self.stufe = norm(self.felder.get("stufe", ""))
        self._parse_fragebaum(read(folder, "01-fragebaum.md") or "")
        self.suchlog = table_with(read(folder, "02-suchlog.md"), "#")
        self.quellen = table_with(read(folder, "03-quellen.md"), "ID")
        self.fakten = table_with(read(folder, "04-fakten.md"), "ID")
        self.luecken = table_with(read(folder, "06-luecken.md"), "Blattfrage")
        self.quellen_by_id = {r.get("id"): r for r in self.quellen if r.get("id")}
        self.fakten_by_id = {r.get("id"): r for r in self.fakten if r.get("id")}

    def _parse_fragebaum(self, text):
        self.facetten = {}
        self.leaves = []
        current = None
        for line in text.splitlines():
            m = re.match(r"^##\s+(A\d+)\b\s*(.*)$", line)
            if m:
                current = m.group(1)
                self.facetten[current] = {"title": m.group(2).strip(), "leaves": [], "nicht_relevant": False}
                continue
            if current and "nicht relevant" in norm(line) and not line.lstrip().startswith("|"):
                self.facetten[current]["nicht_relevant"] = True
        for heading, header, rows in parse_tables(text):
            m = re.match(r"^(A\d+)\b", heading)
            if not m or not header or header[0] != "id":
                continue
            for r in rows:
                if not (r.get("id") or r.get("blattfrage")):
                    continue
                r["_facette"] = m.group(1)
                self.facetten.setdefault(m.group(1), {"title": "", "leaves": [], "nicht_relevant": False})
                self.facetten[m.group(1)]["leaves"].append(r)
                self.leaves.append(r)
        self.leaves_by_id = {r.get("id"): r for r in self.leaves if r.get("id")}


    def read_sources(self):
        return [q for q in self.quellen if norm(q.get("gelesen")) in ("voll", "teilweise")]

    def fact_status_counts(self):
        counts = {s: 0 for s in ("belegt", "einfach", "umstritten", "erfahrung", "unbelegt")}
        for f in self.fakten:
            st = norm(f.get("status")) or "(leer)"
            counts[st] = counts.get(st, 0) + 1
        return counts

    def task_languages(self):
        return [language_code(s) for s in re.split(r"[,;/]| und | and ", self.felder.get("sprachen", "")) if s.strip()]

    def query_languages(self):
        counts = {}
        guessed = 0
        for s in self.suchlog:
            lang = language_code(s.get("sprache", ""))
            if not lang:
                lang = guess_language(s.get("anfrage"))
                guessed += 1
            counts[lang] = counts.get(lang, 0) + 1
        return counts, guessed

    def language_problems(self):
        total = len(self.suchlog)
        if total < MIN_QUERIES_FOR_LANGUAGE_CHECK:
            return []
        counts, guessed = self.query_languages()
        problems = []
        for lang in self.task_languages():
            if guessed and lang not in ("de", "en"):
                problems.append(
                    "Sprache '%s': ohne Spalte `Sprache` im Suchlog nicht zählbar (nur de/en werden erkannt)" % lang
                )
                continue
            n = counts.get(lang, 0)
            if n / total < MIN_LANGUAGE_SHARE:
                problems.append(
                    "Sprache '%s': %d von %d Suchanfragen (%d %%), Soll mindestens %d %%"
                    % (lang, n, total, round(100 * n / total), round(100 * MIN_LANGUAGE_SHARE))
                )
        return problems

    def runden(self):
        values = [to_int(self.felder.get("runde"), 0) or 0]
        for rows, col in ((self.suchlog, "runde"), (self.quellen, "runde"), (self.fakten, "runde")):
            values += [to_int(r.get(col), 0) or 0 for r in rows]
        return max(values)

    def relevant_branches(self):
        return [b for b, _ in FACETTEN if self.facetten.get(b, {}).get("leaves")]

    def branch_round_stats(self, branch, rnd):
        def touches(cell):
            return any(i.split(".")[0] == branch for i in split_ids(cell, "A"))

        sources = sum(
            1 for q in self.read_sources() if to_int(q.get("runde")) == rnd and touches(q.get("blattfragen"))
        )
        queries = sum(1 for s in self.suchlog if to_int(s.get("runde")) == rnd and touches(s.get("blattfrage")))
        facts = sum(1 for f in self.fakten if to_int(f.get("runde")) == rnd and touches(f.get("blattfrage")))
        new_leaves = sum(
            1 for l in self.facetten.get(branch, {}).get("leaves", []) if (to_int(l.get("runde"), 0) or 0) == rnd
        )
        effort = sources >= MIN_EFFORT or queries >= MIN_EFFORT
        quiet = effort and facts < NEWS_FACTS and new_leaves == 0
        return {"sources": sources, "queries": queries, "facts": facts, "new_leaves": new_leaves, "quiet": quiet}

    def streak(self, branch):
        n = 0
        for rnd in range(self.runden(), 0, -1):
            if not self.branch_round_stats(branch, rnd)["quiet"]:
                break
            n += 1
        return n


    def stufe_werte(self):
        return STUFEN.get(self.stufe)

    def gate1(self):
        problems = []
        for b, title in FACETTEN:
            f = self.facetten.get(b)
            if f is None:
                problems.append("Facette %s %s fehlt im Fragebaum" % (b, title))
            elif not f["leaves"] and not f["nicht_relevant"]:
                problems.append("Facette %s %s hat weder Blattfragen noch 'nicht relevant, weil …'" % (b, title))
        werte = self.stufe_werte()
        if werte and len(self.leaves) < werte["leaves"]:
            problems.append("nur %d Blattfragen, Stufe %s verlangt %d" % (len(self.leaves), self.stufe, werte["leaves"]))
        return problems

    def gate6(self):
        werte = self.stufe_werte()
        if not werte:
            return ["Stufe '%s' unbekannt, erlaubt: %s" % (self.felder.get("stufe", ""), ", ".join(STUFEN))]
        problems = []
        if len(self.read_sources()) < werte["pages"]:
            problems.append("%d Quellen gelesen, Soll %d" % (len(self.read_sources()), werte["pages"]))
        if len(self.suchlog) < werte["queries"]:
            problems.append("%d Suchanfragen, Soll %d" % (len(self.suchlog), werte["queries"]))
        if werte["streak"]:
            for b in self.relevant_branches():
                s = self.streak(b)
                if s < werte["streak"]:
                    problems.append("Ast %s: %d Runde(n) ohne Neues, Soll %d" % (b, s, werte["streak"]))
        return problems

    def gate7(self):
        problems = []
        logged = {to_int(s.get("#")) for s in self.suchlog}
        gap_rows = {}
        for r in self.luecken:
            for leaf in split_ids(r.get("blattfrage"), "A"):
                gap_rows[leaf] = r
        for leaf in self.leaves:
            status = norm(leaf.get("status"))
            lid = leaf.get("id")
            if status in ("offen", "teilweise"):
                problems.append("Blattfrage %s ist noch '%s'" % (lid, status))
            elif status == "luecke":
                row = gap_rows.get(lid)
                if not row:
                    problems.append("Lücke %s fehlt in 06-luecken.md" % lid)
                    continue
                tried = {n for n in split_ids(row.get("versuchte anfragen"), "#") if n in logged}
                if len(tried) < MIN_GAP_QUERIES:
                    problems.append(
                        "Lücke %s: %d gültige Suchlog-Nummern, Soll %d" % (lid, len(tried), MIN_GAP_QUERIES)
                    )
        return problems
