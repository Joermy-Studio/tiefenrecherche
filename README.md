# Tiefenrecherche

![Ablauf der Tiefenrecherche](docs/bilder/ablauf.png)

Agent-Skill für erschöpfende, belegte Webrecherche zu jedem Thema. Auch kleinere Modelle
sollen nicht nach wenigen Seiten aufhören: Fragebaum, Suchmatrix, Quellenregister,
Faktenliste mit Zitat, Sättigung als Abbruchkriterium und Prüfskripte.

## Aufbau

```text
tiefenrecherche/          der Skill selbst
├── SKILL.md              Kernvertrag, immer geladen
├── references/           werden je Phase nachgeladen
├── templates/            die acht Arbeitsdateien
└── scripts/
    ├── stand.py          init / check: Arbeitsordner anlegen, Zähler, Tore 1, 6, 7
    ├── pruefen.py        Belegprüfung vor der Abgabe
    ├── rechercheordner.py  gemeinsamer Tabellen-Parser
    └── tests/
installieren.py           verknüpft den Skill per Junction nach %USERPROFILE%\.claude\skills\tiefenrecherche
```

## Benutzen

```bash
python installieren.py
```

Danach in Claude Code oder OpenCode: `Tiefenrecherche zu <Thema>, Stufe tief`.

Skripte von Hand:

```bash
python tiefenrecherche/scripts/stand.py init "Recherchen/2026-10-24 - Thema" --thema "Thema" --stufe tief
python tiefenrecherche/scripts/stand.py check "Recherchen/2026-10-24 - Thema"
python tiefenrecherche/scripts/pruefen.py "Recherchen/2026-10-24 - Thema"
```

Der Arbeitsordner kann überall liegen; alle Skripte arbeiten mit dem angegebenen Pfad.

## Tests

```bash
python -I -m unittest discover -s tiefenrecherche/scripts/tests
```

Nur Python-Standardbibliothek, ab Python 3.8.
