# Scrub report

Status: draft for review; internal, mechanical, not reviewed. The repo is intended to be public after review, so the rules are strict: no client, case, party, judge, file-number, dollar or address data; no internal paths; no description of any particular matter; no statements about results or outcomes for clients.

Scanned before the commit with `scrub_scan_1207_V1.py` (kept outside this repo; it reads the practice's client list read-only, so it is not published). 29 files scanned (everything except `.git` and this report), 535 client/party name tokens checked as whole words, case-insensitive.

## Allowed hits (by file and line)

Two allowed identifiers: the tester's full firm name (attribution and MIT license copyright holder) and one contact address, info@greenetrial.com (chosen by the owner for the checkpoint-test offer).

Firm name:

- `README.md` line 3 (tester attribution)
- `README.md` line 43 (contents table, license row)
- `README.md` line 84 (DAIS section: "Greene Trial Law" named as the separate firm)
- `LICENSE.md` line 3 (copyright holder)

DAIS Analytics (allowed, added deliberately at the owner's decision for this repo only):

- `README.md` line 82 (section heading), line 84 (section text, two mentions). The section describes DAIS only as a separate business with its own contact, says nothing about referrals between DAIS and the firm, and has no pricing. Its description and website were supplied by the owner.

Third-party names (allowed, added deliberately at the owner's decision): Turnstone Lambda / eousphoros / Turnstone project, Wendell of Level1Techs, and the Level1Techs forum, with public links. Hits (file:line): README.md:5, README.md:7, README.md:9, README.md:10, README.md:11, README.md:12, RUN_YOUR_CHECKPOINT.md:73. Facts about Lambda are limited to what the project's forum thread and Hugging Face card say (Apache-2.0, Qwen3.8 27B base, distillation then GRPO-style RL, 262K native context, BF16/FP8 only); no endorsement by anyone is claimed.

DAIS website (allowed): `https://www.daisanalytics.com` at `README.md` line 84. The owner's full name ("David Greene", as the DAIS venture's owner) is also an allowed hit at `README.md` line 84.

Contact address (the only allowed `@` hit):

- `README.md` line 94 (Contact section)
- `RUN_YOUR_CHECKPOINT.md` line 68 (offer)

The scanner removes that exact phrase before matching and lists every occurrence; the five lines above are all of them.

## Patterns checked and hit counts

| Pattern checked | Hits | Explanation |
|---|---|---|
| Client / party name tokens from the practice's dashboard client list (535 tokens, whole word) | 41 (including 19 in this report's own text) | **No client or party name.** Every hit is (a) the firm's own name and owner's first name, already listed as allowed above (Greene / Trial / Law / David, in README, LICENSE.md, RUN_YOUR_CHECKPOINT.md and this report), or (b) a common English word or product name that also appears in the dashboard's free-text client field: firm, Claude (the tool's name), notes, admin, colon. No owner-decision tags remain. One earlier real collision (a synthetic vendor name equal to a client first name) was renamed in the data; two heading words were reworded. |
| Case numbers `\d{2,4}-?CA-?\d+` | 0 |  |
| Case numbers `20\d\dCA` | 0 |  |
| The practice's initials, other firm names, principals' and adverse parties' names (six name patterns plus substrings; exact strings withheld on purpose) | 0 | Zero apart from the **allowed** phrase, the tester's full firm name used for attribution and as the license copyright holder (listed above; not counted). A local model tag containing the initials was renamed `...-prod` in all CSVs and scripts. |
| File numbers (4-digit numbers starting with 3, standalone) | 0 | Three synthetic invoice/account numbers that matched were changed to `8xxx` in both V4 data files; the RNG seed in `gen_hard_set_1207_V4.py` was rewritten in hex (same value). |
| Email addresses or handles (the at-sign character) | 0 | Zero apart from the **allowed** contact address listed above (README.md:94, RUN_YOUR_CHECKPOINT.md:68; not counted). |
| Paths into the practice's internal drive trees | 0 |  |
| Any drive-letter, WSL-mount, home-directory or user-profile path | 0 | The production modelfile is not included because it contains local file paths. |
| `$` amounts | 1533 | **Intentional.** All are invented amounts inside the synthetic invoices, ledgers and statements in `eval/`, the generators that print them, threshold strings in prompts, and the invented example in `prompts/EXTRACTION_PROMPT_DEIDENTIFIED.md`. No real amount is included. |
| Phone numbers | 0 |  |
| IP addresses | 0 |  |
| Hostnames / URLs | 6 | Only the public Ollama default endpoint (`localhost` with the standard Ollama port) as the default value of an `OLLAMA_URL` override in `RUN_YOUR_CHECKPOINT.md` and the two runners. Not our configuration, and no other host appears. |
| Credential-shaped strings (`sk-`, AKIA, api key, bearer, secret/password words, 32+ hex, 40+ base64) | 1 | `.gitignore` lists a secrets-file exclusion pattern. No credential is present. |
| The word "token(s)" | 22 | Informational: all refer to LLM tokens (output caps, counts), not credentials. |
| Ports (the word 'port' or a colon plus 4-5 digits) | 7 | The standard Ollama endpoint above (docs and runners), a JSON-style `"num_predict":6000` in the runner that the pattern mistakes for a port, and one sentence in `docs/STACK.md` saying ports are left out. No port from our deployment. |
| Usernames / account names / logins | 0 |  |
| Crontab lines, cron, scheduled-task names | 0 |  |
| MCP config files or server names | 0 |  |
| Mailbox / email integrations (mailbox, IMAP, SMTP, Gmail, Outlook, inbox, email) | 4 | 'email' appears only as a synthetic document type in two `FINDINGS.md` sentences ('an email that forwards an invoice') and in the word 'email' beside the allowed contact address. No integration is described. |
| Security-posture words (vulnerability, exploit, firewall, weakness, hardening) | 1 | One hit: the phrase 'model weakness' about an eval flaw in `docs/STACK.md`. Nothing about our security posture except the generic Open WebUI admin-visibility caveat. |
| Internal script and flag names (stop-job flags, backfill markers, hidden-launcher or tripwire scripts, sweep scripts) | 0 |  |

This report itself matches some patterns only because it names them (the owner-decision tag, the word token, secret/password words, the endpoint wording); it contains no firm, client, path, address or number identifiers.

## Excluded on purpose (never copied)

All real-work run files and logs (every real-document trial and job output), the inbox triage CSV, per-task run logs, the production Modelfile (contains local paths), the production system prompts (practice-specific; described generically in `README.md`), any secrets or credentials, and anything on the practice's never-open list. Real-work results appear only as aggregate model scores and failure types in `FINDINGS.md` section 4. `docs/STACK.md` is written generically: no ports, hostnames, addresses, usernames, paths, crontab lines, scheduled-task names, MCP configuration, mailbox/email integrations or script names.

## Production prompt (de-identified)

`prompts/EXTRACTION_PROMPT_DEIDENTIFIED.md` is a rewritten copy of the structure of one production extraction prompt, **read line by line and cleared by the owner as written**. Stripped: field names that reveal client workflows (workflow-specific fields were dropped), firm, vendor and case names, paths, and any example from a real document (the example is invented). Kept: the structure (evidence-first `_reasoning` key, enum, output rules, post-checks). Scanner result for this file: no name, path, case, file-number or address hits; its only matches are the invented example's `$` amounts, and nothing else (the former held banner and tag are removed).

## Open items for the owner

A final human read of `FINDINGS.md` section 4 and `docs/STACK.md` before any publication. Nothing has been pushed; there is no remote.
