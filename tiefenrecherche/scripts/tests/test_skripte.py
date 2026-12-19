import contextlib
import io
import os
import re
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import pruefen
import stand
from rechercheordner import FACETTEN, Ordner, normalize_url, split_cells


def run(fn, argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = fn(argv)
    return code, out.getvalue()


def append(folder, name, lines):
    with io.open(os.path.join(folder, name), "a", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def replace(folder, name, old, new):
    path = os.path.join(folder, name)
    with io.open(path, encoding="utf-8") as f:
        text = f.read()
    assert old in text, old
    with io.open(path, "w", encoding="utf-8") as f:
        f.write(text.replace(old, new, 1))


def build_passing(folder, stufe="schnell"):
    code, out = run(stand.main, ["init", folder, "--thema", "Testthema", "--stufe", stufe])
    assert code == 0, out
    rows = ["| A1.%d | Frage %d? | beantwortet | 0 |" % (i, i) for i in range(1, 10)]
    replace(folder, "01-fragebaum.md", "## A1 Begriff und Abgrenzung\n\n| ID | Blattfrage | Status | Runde |\n|---|---|---|---:|\n",
            "## A1 Begriff und Abgrenzung\n\n| ID | Blattfrage | Status | Runde |\n|---|---|---|---:|\n" + "\n".join(rows) + "\n")
    for b, title in FACETTEN[1:]:
        header = "## %s %s\n\n| ID | Blattfrage | Status | Runde |\n|---|---|---|---:|\n" % (b, title)
        replace(folder, "01-fragebaum.md", header, "## %s %s\n\nnicht relevant, weil Test.\n" % (b, title))
    append(folder, "02-suchlog.md",
           ["| %d | 1 | A1.%d | anfrage %d | %s | web_search | 10 | Q%03d |"
            % (i, i % 9 + 1, i, "de" if i % 2 else "en", i % 12 + 1) for i in range(1, 16)])
    append(folder, "03-quellen.md",
           ["| Q%03d | Titel %d | https://example%d.org/seite | Behörde | A | 2026-01-01 | de | voll | 1 | A1.%d | |"
            % (i, i, i, i % 9 + 1) for i in range(1, 13)])
    append(folder, "04-fakten.md",
           ["| F%03d | Aussage %d. | Q%03d, Q%03d | \"wörtlich %d\" | A1.%d | belegt | 1 |"
            % (i, i, i, i % 12 + 1, i, i) for i in range(1, 10)])
    replace(folder, "Bericht.md", "## Kurzantwort\n", "## Kurzantwort\n\nKurz gesagt stimmt es [F001, F002].\n")
    replace(folder, "Bericht.md", "## Im Detail\n", "## Im Detail\n\n### A1\n\nDetail eins [F003].\n\nDetail zwei [F004].\n")
    replace(folder, "Bericht.md", "| ID | Titel | URL | Bewertung | Datum |\n|---|---|---|---|---|\n",
            "| ID | Titel | URL | Bewertung | Datum |\n|---|---|---|---|---|\n| Q001 | Titel 1 | https://example1.org/seite | A | 2026-01-01 |\n")


class Basis(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.folder = os.path.join(self.tmp, "2026-10-24 - Test")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def pruefen(self):
        return run(pruefen.main, [self.folder])


class TestHilfen(unittest.TestCase):
    def test_url_normalisierung(self):
        a = normalize_url("https://www.Example.org/a/?utm_source=x&id=3#top")
        b = normalize_url("http://example.org/a?id=3")
        self.assertEqual(a, b)

    def test_escaped_pipe_in_zelle(self):
        self.assertEqual(split_cells("| F1 | a \\| b | Q1 |"), ["F1", "a | b", "Q1"])


class TestInit(Basis):
    def test_legt_alle_dateien_an(self):
        code, _ = run(stand.main, ["init", self.folder, "--thema", "X"])
        self.assertEqual(code, 0)
        self.assertEqual(Ordner(self.folder).missing, [])
        self.assertEqual(Ordner(self.folder).stufe, "tief")

    def test_ueberschreibt_nichts(self):
        os.makedirs(self.folder)
        with open(os.path.join(self.folder, "eigen.txt"), "w") as f:
            f.write("bleibt")
        code, out = run(stand.main, ["init", self.folder, "--thema", "X"])
        self.assertEqual(code, 2)
        self.assertIn("nicht leer", out)

    def test_unbekannte_stufe(self):
        code, out = run(stand.main, ["init", self.folder, "--thema", "X", "--stufe", "mittel"])
        self.assertEqual(code, 2)

    def test_umlaut_stufe(self):
        code, _ = run(stand.main, ["init", self.folder, "--thema", "X", "--stufe", "erschöpfend"])
        self.assertEqual(code, 0)
        self.assertEqual(Ordner(self.folder).stufe, "erschoepfend")


class TestGutfall(Basis):
    def test_vollstaendige_schnell_recherche_besteht(self):
        build_passing(self.folder)
        code, out = self.pruefen()
        self.assertEqual(code, 0, out)
        self.assertIn("OK: keine Fehler", out)

    def test_check_schreibt_zaehler(self):
        build_passing(self.folder)
        code, out = run(stand.main, ["check", self.folder])
        self.assertEqual(code, 0)
        self.assertIn("Tor 6: bestanden", out)
        with io.open(os.path.join(self.folder, "00-stand.md"), encoding="utf-8") as f:
            text = f.read()
        self.assertIn("| Quellen gelesen (voll + teilweise) | 12 | 10 |", text)
        run(stand.main, ["check", self.folder])
        with io.open(os.path.join(self.folder, "00-stand.md"), encoding="utf-8") as f:
            self.assertEqual(f.read().count("<!-- zaehler:start -->"), 1)


class TestFehlerfaelle(Basis):

    def setUp(self):
        super().setUp()
        build_passing(self.folder)

    def assertFehler(self, muster):
        code, out = self.pruefen()
        self.assertEqual(code, 1, out)
        self.assertRegex(out, muster)

    def test_beleg_im_bericht_fehlt(self):
        replace(self.folder, "Bericht.md", "[F003]", "[F999]")
        self.assertFehler(r"Beleg \[F999\]")

    def test_fakt_ohne_quelle(self):
        replace(self.folder, "04-fakten.md", "| Q001, Q002 |", "|  |")
        self.assertFehler(r"F001 hat keine Quelle")

    def test_fakt_aus_ungelesener_quelle(self):
        replace(self.folder, "03-quellen.md", "| de | voll | 1 | A1.2 |", "| de | nein |  | A1.2 |")
        self.assertFehler(r"ungelesen")

    def test_doppelte_url(self):
        replace(self.folder, "03-quellen.md", "https://example2.org/seite", "https://www.example1.org/seite/?utm_source=x")
        self.assertFehler(r"dieselbe Seite")

    def test_belegt_mit_nur_einer_quelle(self):
        replace(self.folder, "04-fakten.md", "| Q001, Q002 |", "| Q001 |")
        self.assertFehler(r"F001 ist 'belegt'")

    def test_einfach_ohne_starke_quelle(self):
        replace(self.folder, "04-fakten.md", "| Q001, Q002 | \"wörtlich 1\" | A1.1 | belegt |",
                "| Q001 | \"wörtlich 1\" | A1.1 | einfach |")
        replace(self.folder, "03-quellen.md", "| Q001 | Titel 1 | https://example1.org/seite | Behörde | A |",
                "| Q001 | Titel 1 | https://example1.org/seite | Forum | D |")
        self.assertFehler(r"F001 ist 'einfach'")

    def test_zitat_fehlt(self):
        replace(self.folder, "04-fakten.md", "\"wörtlich 1\"", "")
        self.assertFehler(r"F001 hat kein wörtliches Zitat")

    def test_doppelte_id(self):
        append(self.folder, "04-fakten.md", ["| F001 | Doppelt. | Q001, Q002 | \"x\" | A1.1 | belegt | 1 |"])
        self.assertFehler(r"ID F001 kommt mehrfach vor")

    def test_facette_stillschweigend_leer(self):
        replace(self.folder, "01-fragebaum.md", "## A10 Probleme und Risiken\n\nnicht relevant, weil Test.\n",
                "## A10 Probleme und Risiken\n\n")
        self.assertFehler(r"A10 Probleme und Risiken hat weder")

    def test_zu_wenige_quellen(self):
        path = os.path.join(self.folder, "03-quellen.md")
        with io.open(path, encoding="utf-8") as f:
            text = f.read()
        text = re.sub(r"\| de \| voll \| 1 \| A1\.(\d) \|", lambda m: "| de | nein |  | A1.%s |" % m.group(1), text)
        text = text.replace("| Q001 | Titel 1 | https://example1.org/seite | Behörde | A | 2026-01-01 | de | nein |  |",
                            "| Q001 | Titel 1 | https://example1.org/seite | Behörde | A | 2026-01-01 | de | voll | 1 |")
        with io.open(path, "w", encoding="utf-8") as f:
            f.write(text)
        self.assertFehler(r"Tor 6: \d+ Quellen gelesen, Soll 10")

    def test_offene_blattfrage(self):
        replace(self.folder, "01-fragebaum.md", "| A1.9 | Frage 9? | beantwortet |", "| A1.9 | Frage 9? | offen |")
        self.assertFehler(r"Tor 7: Blattfrage A1.9 ist noch 'offen'")

    def test_luecke_mit_zu_wenig_versuchen(self):
        replace(self.folder, "01-fragebaum.md", "| A1.9 | Frage 9? | beantwortet |", "| A1.9 | Frage 9? | luecke |")
        append(self.folder, "06-luecken.md", ["| A1.9 | alles | #1, #2 | neu | Archiv |"])
        self.assertFehler(r"Lücke A1.9: 2 gültige Suchlog-Nummern, Soll 5")

    def test_luecke_mit_genug_versuchen_besteht(self):
        replace(self.folder, "01-fragebaum.md", "| A1.9 | Frage 9? | beantwortet |", "| A1.9 | Frage 9? | luecke |")
        append(self.folder, "06-luecken.md", ["| A1.9 | alles | #1, #2, #3, #4, #5 | neu | Archiv |"])
        code, out = self.pruefen()
        self.assertEqual(code, 0, out)

    def test_beantwortet_ohne_fakt(self):
        replace(self.folder, "01-fragebaum.md", "| A1.9 | Frage 9? |", "| A1.9 | Frage 9? |")
        replace(self.folder, "04-fakten.md", "| A1.9 | belegt |", "| A1.1 | belegt |")
        self.assertFehler(r"Blattfrage A1.9 ist 'beantwortet', aber kein Fakt")

    def test_platzhalter_im_bericht(self):
        replace(self.folder, "Bericht.md", "## Kurzantwort", "## Kurzantwort\n\n{{noch offen}}")
        self.assertFehler(r"Platzhalter")

    def test_marke_in_code_ist_kein_beleg(self):
        replace(self.folder, "Bericht.md", "## Prüfergebnis\n",
                "## Prüfergebnis\n\nGegenprobe mit `[F999]`:\n\n```text\nFEHLER: Beleg [F998] gibt es nicht\n```\n")
        code, out = self.pruefen()
        self.assertEqual(code, 0, out)

    def test_absatz_ohne_beleg_ist_warnung(self):
        replace(self.folder, "Bericht.md", "Detail zwei [F004].", "Detail zwei ohne Beleg.")
        code, out = self.pruefen()
        self.assertEqual(code, 0, out)
        self.assertIn("WARNUNG: Absatz ohne Beleg", out)


class TestSaettigung(Basis):
    def test_tief_braucht_zwei_ruhige_runden(self):
        build_passing(self.folder, stufe="tief")
        o = Ordner(self.folder)
        self.assertEqual(o.streak("A1"), 0)
        problems = o.gate6()
        self.assertTrue(any("Ast A1: 0 Runde(n) ohne Neues, Soll 2" in p for p in problems), problems)

    def test_ruhige_runden_zaehlen(self):
        build_passing(self.folder, stufe="tief")
        append(self.folder, "02-suchlog.md",
               ["| %d | %d | A1.1 | neue anfrage %d | en | web_search | 3 | — |" % (100 + i, 2 + i // 5, i) for i in range(10)])
        o = Ordner(self.folder)
        self.assertEqual(o.runden(), 3)
        self.assertEqual(o.streak("A1"), 2)

    def test_nichtstun_zaehlt_nicht(self):
        build_passing(self.folder, stufe="tief")
        append(self.folder, "02-suchlog.md",
               ["| %d | 2 | A1.1 | wenig %d | en | web_search | 3 | — |" % (100 + i, i) for i in range(2)])
        self.assertEqual(Ordner(self.folder).streak("A1"), 0)


OLD_SUCHLOG = "# Suchlog\n\n| # | Runde | Blattfrage | Anfrage | Werkzeug | Treffer | Übernommen |\n|---:|---:|---|---|---|---:|---|\n"


class TestSprachenUndStatus(Basis):
    def setUp(self):
        super().setUp()
        build_passing(self.folder)

    def write_old_suchlog(self, queries):
        rows = ["| %d | 1 | A1.1 | %s | web_search | 5 | — |" % (i + 1, q) for i, q in enumerate(queries)]
        with io.open(os.path.join(self.folder, "02-suchlog.md"), "w", encoding="utf-8") as f:
            f.write(OLD_SUCHLOG + "\n".join(rows) + "\n")

    def test_status_zaehlung_in_check(self):
        replace(self.folder, "04-fakten.md", "| A1.9 | belegt |", "| A1.9 | erfahrung |")
        code, out = run(stand.main, ["check", self.folder])
        self.assertEqual(code, 0)
        self.assertIn("| davon belegt | 8 | — |", out)
        self.assertIn("| davon erfahrung | 1 | — |", out)
        self.assertIn("| davon einfach | 0 | — |", out)

    def test_ungueltiger_status_wird_mitgezaehlt(self):
        replace(self.folder, "04-fakten.md", "| A1.9 | belegt |", "| A1.9 | sicher |")
        self.assertEqual(Ordner(self.folder).fact_status_counts()["sicher"], 1)

    def test_sprachen_in_check(self):
        code, out = run(stand.main, ["check", self.folder])
        self.assertIn("| Suchanfragen de | 8 | — |", out)
        self.assertIn("| Suchanfragen en | 7 | — |", out)

    def test_ausgewogene_sprachen_keine_warnung(self):
        code, out = self.pruefen()
        self.assertNotIn("Sprachen:", out)

    def test_sprache_unter_20_prozent_warnt(self):
        path = os.path.join(self.folder, "02-suchlog.md")
        with io.open(path, encoding="utf-8") as f:
            text = f.read().replace("| de |", "| en |")
        with io.open(path, "w", encoding="utf-8") as f:
            f.write(text)
        code, out = self.pruefen()
        self.assertEqual(code, 0, out)
        self.assertIn("WARNUNG: Sprachen: Sprache 'de': 0 von 15 Suchanfragen (0 %), Soll mindestens 20 %", out)
        _, out = run(stand.main, ["check", self.folder])
        self.assertIn("Warnung Sprachen: Sprache 'de'", out)

    def test_alte_suchlogs_ohne_spalte_werden_geschaetzt(self):
        self.write_old_suchlog(["OpenCode Websuche MCP einrichten Anleitung"] + ["tavily search api country %d" % i for i in range(20)])
        counts, guessed = Ordner(self.folder).query_languages()
        self.assertEqual((counts.get("de"), counts.get("en"), guessed), (1, 20, 21))
        code, out = self.pruefen()
        self.assertIn("Sprache 'de': 1 von 21 Suchanfragen (5 %)", out)
        _, out = run(stand.main, ["check", self.folder])
        self.assertIn("| davon Sprache geschätzt (Spalte leer) | 21 | — |", out)

    def test_andere_sprache_ohne_spalte_nicht_zaehlbar(self):
        replace(self.folder, "00-stand.md", "| Sprachen | de, en |", "| Sprachen | Deutsch, Japanisch |")
        self.write_old_suchlog(["kosten für x %d" % i for i in range(12)])
        code, out = self.pruefen()
        self.assertIn("Sprache 'ja': ohne Spalte `Sprache` im Suchlog nicht zählbar", out)
        self.assertNotIn("Sprache 'de':", out)

    def test_wenige_anfragen_keine_sprachpruefung(self):
        self.write_old_suchlog(["only english %d" % i for i in range(9)])
        self.assertEqual(Ordner(self.folder).language_problems(), [])


class TestSpracherkennung(unittest.TestCase):
    def test_deutsch_ueber_woerter_und_umlaute(self):
        from rechercheordner import guess_language, language_code
        self.assertEqual(guess_language("OpenCode Websuche MCP einrichten Anleitung"), "de")
        self.assertEqual(guess_language("Größe Balkonkraftwerk"), "de")
        self.assertEqual(guess_language("Tavily search API country parameter"), "en")
        self.assertEqual(language_code("Deutsch"), "de")
        self.assertEqual(language_code("de-DE"), "de")


if __name__ == "__main__":
    unittest.main()
