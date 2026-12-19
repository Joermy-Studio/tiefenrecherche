# Report structure

`Bericht.md` follows the house rules of the user's Obsidian vault, so it can be copied into the vault as a note. Fill `templates/Bericht.md` in this order.

| # | Section | Content |
|---:|---|---|
| 1 | Frontmatter | `title`, `erfasst` (today, ISO), `tags`, `status: entwurf`, `referenz:` working folder |
| 2 | `> [!abstract]` | core answer in one sentence |
| 3 | `> [!tip] Einfach erklärt` | the same without technical words, with an everyday comparison |
| 4 | `## Kurzantwort` | 5–10 sentences, every one with a `[F…]` mark |
| 5 | Diagram | at least one Mermaid diagram (process, comparison, timeline). Put node text with brackets or special characters in quotes: `A["Text (so)"]` |
| 6 | `## Im Detail` | one `###` sub-section per relevant branch of the question tree, every factual sentence with `[F…]` |
| 7 | `## Zahlen` | table: value, unit, year, fact ID |
| 8 | `## Erfahrungen` | user reports, always as "Nutzer berichten …" |
| 9 | `> [!warning]` / `> [!failure]` | risks, problems, what does not work |
| 10 | `## Widersprüche` | from `05-widersprueche.md`, with your judgement |
| 11 | `## Lücken` | from `06-luecken.md`: what was not found and where it might be |
| 12 | `## Methode` | level, rounds, queries, sources read / partly / rejected, languages, tool, model, Gate 6 passed yes/no, date |
| 13 | `## Quellen` | every Q-ID used: title, URL, rating, date |
| 14 | `## Prüfergebnis` | output of `pruefen.py` or the ticked checklist below |
| 15 | `## Verwandt` | wikilinks, always `[[00 - Index]]` |

## Writing rules

- Every sentence that states a fact carries at least one mark like `[F012]` or `[F012, F044]`.
- Own conclusions start with `Schlussfolgerung:` and name the facts they rest on.
- Facts with status `erfahrung` or `unbelegt` are always marked as such in the sentence.
- Estimates are marked as estimates.
- No copied paragraphs. Summarise in your own words; quote only short phrases.
- Numbers with unit and year.
- The `## Methode` numbers come from `stand.py`, not from memory.

## Checklist when no shell is available

Copy this list into `## Prüfergebnis` and tick only what you actually checked.

```markdown
- [ ] Every [F] mark in the report exists in 04-fakten.md
- [ ] Every fact has at least one Q-ID that exists in 03-quellen.md
- [ ] No fact comes from a source with Gelesen = nein
- [ ] No URL appears twice in 03-quellen.md
- [ ] Every `belegt` fact has ≥ 2 sources, at least one A/B; every `einfach` fact has one A/B source
- [ ] All 18 facets have leaf questions or a reason
- [ ] Facets A9, A10, A11, A13 are covered
- [ ] Level minimums reached (write the numbers)
- [ ] Gate 6 passed (write rounds without news per branch)
- [ ] No leaf is still `offen` or `teilweise`
- [ ] Every `luecke` has ≥ 5 logged queries
- [ ] The Methode section uses counted numbers
```
