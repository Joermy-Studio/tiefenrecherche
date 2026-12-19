# Rating sources A to D

| Rating | Kind | May prove a fact alone? |
|---|---|---|
| **A** | primary source: law, court decision, standard, study with method section, official documentation, data sheet, source code, original data, authority | yes |
| **B** | trade press, textbooks, review articles, professional associations, careful secondary sources that cite their evidence | yes; for numbers better together with A |
| **C** | general press, blogs by recognised experts, Wikipedia | no, only together with A/B. Use Wikipedia as a signpost to the sources it cites |
| **D** | forums, social media, videos without evidence, shop and advertising pages, machine-written pages without sources | no. Only for user experience, hints, mood. Mark as such in the report |

Downgrade by one level when: no date, no author, an obvious sales interest, or text that looks machine-written and cites nothing.

## Independence

Two sources are independent only if they do not come from the same organisation and one does not copy the other. Ten news sites repeating one press release count as **one** source. When in doubt, count them as one.

## Fact status

| Status | Condition |
|---|---|
| `belegt` | at least 2 independent sources, at least one rated A or B |
| `einfach` | exactly one source rated A or B |
| `umstritten` | sources contradict each other → row in `05-widersprueche.md` |
| `erfahrung` | only D sources; in the report always "Nutzer berichten …" |
| `unbelegt` | only C or weaker, not confirmed |

`pruefen.py` checks that `belegt` has ≥ 2 Q-IDs with at least one A/B, and that `einfach` has at least one A/B.

## Read status in 03-quellen.md

| Value | Meaning |
|---|---|
| `voll` | whole page read |
| `teilweise` | page was cut off or only partly reachable; say what is missing in `Notiz` |
| `nein` | not read yet. Facts from such a source are an error |

## Contradictions

When two facts contradict each other:
1. Write both as facts with their own sources.
2. Add a row to `05-widersprueche.md`: which is newer, which source is stronger, which one you trust and why.
3. Set both facts to `umstritten` unless one is clearly outdated; then mark the old one `unbelegt` with the note "veraltet".
