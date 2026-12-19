import argparse
import datetime
import io
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from rechercheordner import DATEIEN, FACETTEN, STUFEN, Ordner, norm

TEMPLATES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "templates")
MARK_START = "<!-- zaehler:start -->"
MARK_END = "<!-- zaehler:end -->"


def _utf8_stdout():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass


def cmd_init(args):
    folder = os.path.abspath(args.ordner)
    stufe = norm(args.stufe)
    if stufe not in STUFEN:
        print("FEHLER: Stufe '%s' unbekannt, erlaubt: %s" % (args.stufe, ", ".join(STUFEN)))
        return 2
    if os.path.isdir(folder) and os.listdir(folder):
        print("FEHLER: %s ist nicht leer. Zum Fortsetzen: stand.py check" % folder)
        return 2
    os.makedirs(folder, exist_ok=True)
    values = {
        "{{thema}}": args.thema,
        "{{zweck}}": args.zweck,
        "{{stufe}}": stufe,
        "{{zeitraum}}": args.zeitraum,
        "{{region}}": args.region,
        "{{sprachen}}": args.sprachen,
        "{{ordner}}": folder,
        "{{datum}}": datetime.date.today().isoformat(),
    }
    for name in DATEIEN:
        src = os.path.join(TEMPLATES, name)
        dst = os.path.join(folder, name)
        if name in ("00-stand.md", "Bericht.md"):
            with io.open(src, encoding="utf-8") as f:
                text = f.read()
            for key, value in values.items():
                text = text.replace(key, value)
            with io.open(dst, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
        else:
            shutil.copyfile(src, dst)
    print("OK: Arbeitsordner angelegt: %s" % folder)
    print("Weiter mit Phase 1: 01-fragebaum.md füllen (references/facetten-katalog.md).")
    return 0


def report(o):
    werte = o.stufe_werte()
    lines = []
    if o.missing:
        lines.append("FEHLER: Dateien fehlen: %s" % ", ".join(o.missing))
    if not werte:
        lines.append("FEHLER: Stufe '%s' unbekannt, erlaubt: %s" % (o.felder.get("stufe", ""), ", ".join(STUFEN)))
        return lines
    read = o.read_sources()
    partly = sum(1 for q in read if norm(q.get("gelesen")) == "teilweise")
    unread = len(o.quellen) - len(read)
    lines.append("Stufe: %s | Runde %d" % (o.stufe, o.runden()))
    lines.append("")
    lines.append("| Zähler | Ist | Soll |")
    lines.append("|---|---:|---:|")
    lines.append("| Blattfragen | %d | %d |" % (len(o.leaves), werte["leaves"]))
    lines.append("| Suchanfragen | %d | %d |" % (len(o.suchlog), werte["queries"]))
    lines.append("| Quellen gelesen (voll + teilweise) | %d | %d |" % (len(read), werte["pages"]))
    lines.append("| davon teilweise | %d | — |" % partly)
    lines.append("| Quellen ungelesen | %d | — |" % unread)
    lines.append("| Fakten | %d | — |" % len(o.fakten))
    for status, n in o.fact_status_counts().items():
        lines.append("| davon %s | %d | — |" % (status, n))
    counts, guessed = o.query_languages()
    for lang in sorted(set(counts) | set(o.task_languages())):
        lines.append("| Suchanfragen %s | %d | — |" % (lang, counts.get(lang, 0)))
    if guessed:
        lines.append("| davon Sprache geschätzt (Spalte leer) | %d | — |" % guessed)
    lines.append("")
    lines.append("| Ast | Facette | Blattfragen | offen/teilweise | Runden ohne Neues | Soll |")
    lines.append("|---|---|---:|---:|---:|---:|")
    for b, title in FACETTEN:
        f = o.facetten.get(b)
        if not f or not f["leaves"]:
            state = "nicht relevant" if f and f["nicht_relevant"] else "LEER"
            lines.append("| %s | %s | 0 | — | %s | — |" % (b, title, state))
            continue
        open_n = sum(1 for l in f["leaves"] if norm(l.get("status")) in ("offen", "teilweise"))
        lines.append(
            "| %s | %s | %d | %d | %d | %d |" % (b, title, len(f["leaves"]), open_n, o.streak(b), werte["streak"])
        )
    lines.append("")
    for name, problems in (("Tor 1", o.gate1()), ("Tor 6", o.gate6()), ("Tor 7", o.gate7())):
        if problems:
            lines.append("%s: NICHT bestanden" % name)
            lines.extend("  - %s" % p for p in problems[:15])
            if len(problems) > 15:
                lines.append("  - … und %d weitere" % (len(problems) - 15))
        else:
            lines.append("%s: bestanden" % name)
    for p in o.language_problems():
        lines.append("Warnung Sprachen: %s" % p)
    return lines


def write_counters(o, lines):
    path = os.path.join(o.folder, "00-stand.md")
    if not os.path.isfile(path) or MARK_START not in o.stand_text or MARK_END not in o.stand_text:
        return False
    head, rest = o.stand_text.split(MARK_START, 1)
    _, tail = rest.split(MARK_END, 1)
    stamp = "Gezählt mit stand.py am %s" % datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    block = "\n".join([MARK_START, stamp, ""] + lines + [MARK_END])
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(head + block + tail)
    return True


def cmd_check(args):
    folder = os.path.abspath(args.ordner)
    if not os.path.isdir(folder):
        print("FEHLER: Ordner %s gibt es nicht. Erst: stand.py init" % folder)
        return 2
    o = Ordner(folder)
    lines = report(o)
    print("\n".join(lines))
    if write_counters(o, lines):
        print("\n(Zähler in 00-stand.md aktualisiert)")
    return 0


def main(argv=None):
    _utf8_stdout()
    p = argparse.ArgumentParser(description="Tiefenrecherche: Stand und Prüftore")
    sub = p.add_subparsers(dest="cmd")
    pi = sub.add_parser("init", help="Arbeitsordner aus den Vorlagen anlegen")
    pi.add_argument("ordner")
    pi.add_argument("--thema", required=True)
    pi.add_argument("--stufe", default="tief")
    pi.add_argument("--zweck", default="")
    pi.add_argument("--zeitraum", default="alles, Stand der letzten 12 Monate gesondert")
    pi.add_argument("--region", default="")
    pi.add_argument("--sprachen", default="de, en")
    pc = sub.add_parser("check", help="Zähler und Tore ausgeben")
    pc.add_argument("ordner")
    args = p.parse_args(argv)
    if args.cmd == "init":
        return cmd_init(args)
    if args.cmd == "check":
        return cmd_check(args)
    p.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
