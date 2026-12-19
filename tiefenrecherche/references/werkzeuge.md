# Tools per environment

Find your environment, use its tool names. The process stays the same everywhere.

| Environment | Search | Read a page | Write files | Run scripts |
|---|---|---|---|---|
| Claude Code | `WebSearch` | `WebFetch` | `Write`, `Edit` | `Bash` / `PowerShell` |
| OpenCode | the web search tool of the configured MCP server | `webfetch` or the MCP fetch tool | built-in file tools | built-in shell |
| JORMY | `web_search` | `web_fetch` | `write_file`, `str_replace_in_file` (only inside the project folder) | `run_command`, only if the shell tool is enabled in the chat |

## Claude Code

- `WebFetch` does not return the raw page. A small model answers your prompt about the page. So always ask for verbatim output, for example: `List every statement about <leaf topic> and about <whole topic> on this page. Quote each one word for word, with numbers and units. Also list the sources the page cites with their URLs.`
- `WebFetch` will not quote more than about 125 characters in one piece. Keep quotes short anyway (rule: max ~25 words); split longer ones.
- `WebSearch` returns a written summary plus a list of links, not raw hits. Treat the whole summary like a snippet: it may point you to pages, it never proves a fact. Log the number of links as `Treffer`.
- Run several `WebSearch` / `WebFetch` calls in parallel where they do not depend on each other.
- Write table rows with the file tools (`Write`, `Edit`) or a small Python script, not with shell heredocs: quotes and backslashes in the rows break the shell (`unexpected EOF while looking for matching`).
- Spot-check quotes before the report: load 3–5 source pages raw (`curl -sL <url>`) and search for the quote text. In the first real run 10 of 10 quotes were found.
- If the Agent tool is available you may give one branch per subagent for phases 3–5. Give each subagent the hard rules, its leaf questions, the queries already in `02-suchlog.md` and the URLs already in `03-quellen.md`. Subagents do **not** write the working files: they return their queries, sources and facts as table rows with temporary IDs. Only you assign the final Q-/F-IDs and write the files, so IDs never collide. Without subagents the skill works the same, only slower.

## OpenCode

- OpenCode has no built-in web search; it comes from an MCP server. If no search tool is listed, stop and tell the user.
- Skill location: `~/.config/opencode/skills/tiefenrecherche/` or `~/.claude/skills/tiefenrecherche/`.

## JORMY

- `web_search` returns at most 20 hits. Always pass `max_results: 20`.
- `web_fetch` returns at most 12 000 characters per call. If the text ends with `[... gekürzt`, call `web_fetch` again with the `start` value given in that line until the page is complete or clearly irrelevant.
- `web_fetch` cannot read PDFs. Look for an HTML version, a summary page, or mark the source `teilweise` with the note "PDF".
- File tools only work inside the chat's project folder. Put the working folder at `<project folder>\Recherchen\<YYYY-MM-DD> - <Thema>\`.
- The skill itself is read with `skill_read` (`name: "tiefenrecherche"`, `file: "references/…"`). `skill_read` also tells you the skill's folder for the script commands.
- DuckDuckGo may block after many fast queries ("keine verwertbare Ergebnisseite"). Then save `00-stand.md` and continue with reading already registered sources before searching again.

## No fetch tool at all

If you can search but cannot read whole pages, stop and tell the user. Hard rule 3 cannot be kept on snippets alone.
