# Search matrix

Plan queries per open leaf. Small models write five queries that all say the same thing. The matrix forces different ones.

## Minimum per open leaf

| Axis | Minimum | Example for "Ab welcher Leistung gilt eine Anlage als Balkonkraftwerk?" |
|---|---|---|
| Phrasings | 3 really different ones (other words, not word order) | `Balkonkraftwerk Leistungsgrenze 800 Watt` · `Steckersolargerät maximale Wechselrichterleistung` · `Mini-PV Grenze Anmeldung` |
| Languages | every task language | `balcony solar power limit Germany 800W` |
| Source-type filter | 1–2 | `site:bundesnetzagentur.de Steckersolar`, `site:vde.com Steckersolar` |
| File type | 1 for facts and numbers | `Steckersolargerät Norm filetype:pdf` |
| Counter-position | 1 for facets A9–A11 | `Balkonkraftwerk Probleme`, `balcony solar regret reddit` |
| Recency | 1 for facet A13 and for every fast-moving topic | `Balkonkraftwerk 2026 neu` (use the current year) |

Before writing a query, look at `02-suchlog.md`. Never run a query that is already logged.

## Operators

Not every engine supports every operator. If the results show an operator was ignored (e.g. `site:` returns other domains), note it in the `Werkzeug` column once and stop relying on it.

| Operator | Effect | Use for |
|---|---|---|
| `"exact phrase"` | exact word order | technical terms, error messages, titles of studies |
| `site:example.org` | one domain only | authorities, vendors, forums |
| `-word` | exclude a word | ads, name clashes |
| `filetype:pdf` | PDFs only | studies, data sheets, official papers |
| `intitle:word` | word in the title | sharpening results |
| `OR` | either term | synonyms in one query |

## Query patterns per source type

| Source type | Patterns |
|---|---|
| Forums, experience | `<topic> site:reddit.com` · `<topic> Erfahrungen Forum` · `<topic> "nach einem Jahr"` · `<topic> "after a year"` |
| Code, technology | `<topic> site:github.com` · `<topic> issue` · `"<exact error message>"` |
| Science | `<topic> site:arxiv.org` · `<topic> study pdf` · `<topic> meta-analysis` · `<topic> review` |
| Law Germany | `<topic> site:gesetze-im-internet.de` · `<topic> Urteil` · `<topic> BGH` · `<topic> Verordnung` |
| Law EU | `<topic> site:eur-lex.europa.eu` |
| Statistics | `<topic> site:destatis.de` · `<topic> Statistik <year>` · `<topic> statistics <year>` |
| Consumer protection | `<topic> Verbraucherzentrale` · `<topic> Stiftung Warentest` |
| Video | `<topic> site:youtube.com` (see video note below) |
| Archive | dead link: `https://web.archive.org/web/2024*/<url>` |

## Lead harvesting

Every page read gives new search words. Write them to "Neue Spuren" in `00-stand.md`:
- technical terms and synonyms you had not used yet
- names of people, companies, products, laws, standards, studies
- numbers that need a primary source

In the next phase 2, turn every lead into at least one query.

## Snowball

| Direction | Do this |
|---|---|
| backward | add the sources the page itself cites to `03-quellen.md` — primary sources first |
| forward | search the exact title of a good source in quotes to find who cites it |
| sideways | search the related terms from lead harvesting |
| person | search the author or organisation: other work, conflicts of interest |
| archive | open dead links via the Internet Archive |

## Video transcripts

If a video matters and no text source covers it, transcribe it with a local or external transcription tool and save the transcript as a source of type `video`. Rate it like its author (usually C or D). Use videos only when text sources are thin; one transcript takes a while.
