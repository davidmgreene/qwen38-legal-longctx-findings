# What we would like from a fine-tune

Use case: **long-context legal document analysis, run locally on one 24 GB GPU**, for bulk mechanical work (classify, extract, flag, summarize). Not citations, not legal analysis, not client- or court-facing text. Ordered by how much each item would change our results.

1. **Reliable structured output without thinking.** Without reasoning room our hard-set exact match is 23-27 %; with an evidence-first field or thinking on it is 87-97 %. A model that gets the same accuracy with a short `_reasoning` field (or none) at ~40-300 output tokens instead of 600-900 would be the biggest win.
2. **Reasoning that costs fewer tokens and does not degrade at higher levels.** "Low" matched "medium"; "xhigh" was slightly worse (truncations, false flags). A trustworthy thinking budget would help.
3. **Constrained JSON that works together with thinking.** In Ollama, JSON-schema `format` plus thinking has returned empty replies. Either the model or its chat template should survive that combination.
4. **Enum and schema adherence on messy input.** On real documents both Qwen3.8 and Qwen4 sometimes emitted a `doc_type` outside the allowed list. Never invent a value; use the "other"/"unknown" value.
5. **Outermost-document judgment.** Classify what the document *is* (a letter that forwards an invoice is a letter), not what it quotes. Our DT01-style tasks are the clearest failures left.
6. **Recall and consistency at 64K+ tokens on legal-style documents** (long agreements, correspondence threads, ledgers, motions). We have not measured degradation as length grows. We would value a model whose answers on a fact buried at 8K, 32K and 64K are the same.
7. **Fewer false positives on audit-style flagging.** Without reasoning room the base model flagged 77 spurious items in 30 tasks; with it, 0. Keep it at 0 when the correct answer is an empty list.
8. **No invented facts; "not stated in the document" over fabrication.** Especially in summaries and when asked for a field that is absent. Citation-safe behavior: if asked for a source, quote or pin cite that is not in the supplied text, say it is not there.
9. **Arithmetic and date handling that is exact** without a calculator: discounts, tax, credits, due dates, weekend detection, per-vendor totals. We reach 100 % with thinking on, 0-90 % without.
10. **Fits 24 GB with room for 64K KV cache.** A dense 27B at Q4_K_M uses about 17 GB reported at 64K with q8_0 KV; larger quants that spill past ~23 GB have been too slow for us (Q5/Q6: about 36 tok/s versus about 115).

Things we would *not* use a fine-tune for: legal research, cite-checking, drafting, or anything that leaves the office as text.

## How we would judge a candidate

Run `eval/` (see `RUN_YOUR_CHECKPOINT.md`): the 90-task Hard V4 set, with and without thinking and with the plain vs evidence-first schema. A candidate is interesting if it beats the base model in the **thinking-off, evidence-first** and **thinking-off, plain** arms (base: 87 % and 23 % on V3), keeps 100 % schema-valid, and does not lose accuracy with thinking on (base: 96.7-97.8 % on V4).
