"""Tiefenrecherche: check a working folder before the report is handed over.

  python pruefen.py "<working folder>"

Prints one line per finding, `FEHLER:` (must be fixed or explained in the
report) or `WARNUNG:` (look at it). Exit code 1 if any FEHLER, else 0.
Reads only, never writes.
"""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from rechercheordner import (
    FACT_STATUS,
    LEAF_STATUS,
    RATINGS,
    READ_STATUS,
    Ordner,
    norm,
    normalize_url,
    split_ids,
    to_int,
)


def section(text, title):
    m = re.search(r"^##\s+%s\s*$(.*?)(?=^##\s|\Z)" % re.escape(title), text, re.S | re.M)
    return m.group(1) if m else None


def strip_code(text):
    text = re.sub(r"```.*?```", "", text or "", flags=re.S)
    return re.sub(r"`[^`\n]*`", "", text)


def fact_marks(text):
    ids = []
    for inner in re.findall(r"\[([^\[\]]*\bF\d+[^\[\]]*)\]", strip_code(text)):
        ids += re.findall(r"\bF\d+\b", inner)
    return ids


def duplicates(values):
    seen, dup = set(), set()
    for v in values:
        if v in seen:
            dup.add(v)
        seen.add(v)
    return sorted(dup)


def check(o):
    err, warn = [], []

    if o.missing:
        err.append("Dateien fehlen: %s" % ", ".join(o.missing))

    for label, rows, key in (
        ("01-fragebaum.md", o.leaves, "id"),
        ("03-quellen.md", o.quellen, "id"),
        ("04-fakten.md", o.fakten, "id"),
        ("02-suchlog.md", o.suchlog, "#"),
    ):
        for d in duplicates([r.get(key) for r in rows if r.get(key)]):
            err.append("%s: ID %s kommt mehrfach vor" % (label, d))

    err += ["Tor 1: %s" % p for p in o.gate1()]
    facts_per_leaf = {}
    for f in o.fakten:
        for leaf in split_ids(f.get("blattfrage"), "A"):
            facts_per_leaf.setdefault(leaf, []).append(f.get("id"))
    for leaf in o.leaves:
        status = norm(leaf.get("status"))
        lid = leaf.get("id")
        if status not in LEAF_STATUS:
            err.append("01-fragebaum.md Zeile %d: Status '%s' bei %s ungültig" % (leaf["_line"], leaf.get("status"), lid))
        if status in ("beantwortet", "umstritten") and lid not in facts_per_leaf:
            err.append("Blattfrage %s ist '%s', aber kein Fakt verweist darauf" % (lid, status))

    urls = {}
    for q in o.quellen:
        qid = q.get("id")
        url = normalize_url(q.get("url"))
        if not url:
            err.append("Quelle %s hat keine URL" % qid)
        elif url in urls:
            err.append("Quelle %s ist dieselbe Seite wie %s (%s)" % (qid, urls[url], q.get("url")))
        else:
            urls[url] = qid
        if norm(q.get("bewertung")).upper() not in RATINGS:
            err.append("Quelle %s: Bewertung '%s' ungültig (A, B, C, D)" % (qid, q.get("bewertung")))
        gelesen = norm(q.get("gelesen"))
        if gelesen not in READ_STATUS:
            err.append("Quelle %s: Gelesen '%s' ungültig (voll, teilweise, nein)" % (qid, q.get("gelesen")))
        elif gelesen != "nein" and to_int(q.get("runde")) is None:
            warn.append("Quelle %s ist gelesen, aber ohne Runde — zählt nicht für die Sättigung" % qid)

    for f in o.fakten:
        fid = f.get("id")
        status = norm(f.get("status"))
        qids = split_ids(f.get("quelle"), "Q")
        if not qids:
            err.append("Fakt %s hat keine Quelle" % fid)
        if not f.get("zitat", "").strip(' "„“'):
            err.append("Fakt %s hat kein wörtliches Zitat" % fid)
        if not split_ids(f.get("blattfrage"), "A"):
            warn.append("Fakt %s ist keiner Blattfrage zugeordnet" % fid)
        for leaf in split_ids(f.get("blattfrage"), "A"):
            if leaf not in o.leaves_by_id:
                err.append("Fakt %s verweist auf Blattfrage %s, die es nicht gibt" % (fid, leaf))
        known = [o.quellen_by_id[q] for q in qids if q in o.quellen_by_id]
        for q in qids:
            if q not in o.quellen_by_id:
                err.append("Fakt %s verweist auf Quelle %s, die es nicht gibt" % (fid, q))
            elif norm(o.quellen_by_id[q].get("gelesen")) == "nein":
                err.append("Fakt %s stammt aus Quelle %s, die als ungelesen geführt wird" % (fid, q))
        strong = [q for q in known if norm(q.get("bewertung")).upper() in ("A", "B")]
        if status not in FACT_STATUS:
            err.append("Fakt %s: Status '%s' ungültig" % (fid, f.get("status")))
        elif status == "belegt" and (len(known) < 2 or not strong):
            err.append("Fakt %s ist 'belegt', braucht aber ≥ 2 Quellen, davon eine A/B" % fid)
        elif status == "einfach" and not strong:
            err.append("Fakt %s ist 'einfach', braucht aber eine A/B-Quelle" % fid)
        if to_int(f.get("runde")) is None:
            warn.append("Fakt %s ohne Runde — zählt nicht für die Sättigung" % fid)

    err += ["Tor 6: %s" % p for p in o.gate6()]
    err += ["Tor 7: %s" % p for p in o.gate7()]
    warn += ["Sprachen: %s" % p for p in o.language_problems()]

    b = o.bericht
    if "{{" in b:
        err.append("Bericht.md enthält noch Platzhalter {{…}}")
    for fid in sorted(set(fact_marks(b))):
        if fid not in o.fakten_by_id:
            err.append("Bericht.md: Beleg [%s] gibt es nicht in 04-fakten.md" % fid)
    for qid in sorted(set(split_ids(section(b, "Quellen") or "", "Q"))):
        if qid not in o.quellen_by_id:
            err.append("Bericht.md, Abschnitt Quellen: %s gibt es nicht in 03-quellen.md" % qid)

    kurz = section(b, "Kurzantwort")
    if kurz is None or not kurz.strip():
        err.append("Bericht.md: Abschnitt '## Kurzantwort' fehlt oder ist leer")
    else:
        for fid in set(fact_marks(kurz)):
            st = norm(o.fakten_by_id.get(fid, {}).get("status"))
            if o.stufe == "erschoepfend" and st and st != "belegt":
                err.append("Kurzantwort stützt sich auf %s (%s); Stufe erschöpfend verlangt 'belegt'" % (fid, st))
            elif st in ("erfahrung", "unbelegt"):
                warn.append("Kurzantwort stützt sich auf %s (%s) — als solches gekennzeichnet?" % (fid, st))

    detail = section(b, "Im Detail")
    if detail is None or not detail.strip():
        err.append("Bericht.md: Abschnitt '## Im Detail' fehlt oder ist leer")
    else:
        prose = re.sub(r"```.*?```", "", detail, flags=re.S)
        for para in re.split(r"\n\s*\n", prose):
            p = para.strip()
            if not p or p.startswith(("#", "|", ">", "![[", "*")):
                continue
            if not fact_marks(p) and not p.startswith("Schlussfolgerung:"):
                warn.append("Absatz ohne Beleg im Detailteil: \"%s…\"" % p[:70].replace("\n", " "))

    if section(b, "Methode") is None:
        err.append("Bericht.md: Abschnitt '## Methode' fehlt")
    if "[[00 - Index]]" not in b:
        warn.append("Bericht.md: Link [[00 - Index]] unter '## Verwandt' fehlt")

    return err, warn


def main(argv=None):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print(__doc__)
        return 2
    folder = os.path.abspath(argv[0])
    if not os.path.isdir(folder):
        print("FEHLER: Ordner %s gibt es nicht" % folder)
        return 2
    err, warn = check(Ordner(folder))
    for e in err:
        print("FEHLER: %s" % e)
    for w in warn:
        print("WARNUNG: %s" % w)
    print("")
    print("Ergebnis: %d Fehler, %d %s" % (len(err), len(warn), "Warnung" if len(warn) == 1 else "Warnungen"))
    if not err:
        print("OK: keine Fehler")
    return 1 if err else 0


if __name__ == "__main__":
    sys.exit(main())
