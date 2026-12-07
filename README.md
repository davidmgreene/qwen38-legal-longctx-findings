# Qwen3.8 27B on long-context legal-document bulk tasks: test findings and an eval you can run

**Status: draft for review. Tested by Greene Trial Law, a Florida plaintiff construction-defect litigation firm.** Internal, mechanical, not reviewed.

This repo is written for people fine-tuning Qwen3.8 27B (for example, in the Level1Techs community). We run Qwen3.8 locally for **bulk, mechanical document work** at a litigation firm (classifying, extracting, flagging, summarizing). We would like a fine-tune that moves toward that use, and we are willing to run community fine-tunes through our own tests.

**Who this is for.** Our findings apply to Qwen3.8 27B fine-tuners in general. We are writing with one in particular in mind: **Turnstone Lambda 671.2** (`eousphoros/turnstone-lambda-671.2`), an Apache-2.0 fine-tune of Qwen3.8 27B by eousphoros of the Turnstone project, discussed on the Level1Techs forum, where the author thanks Wendell of Level1Techs for contributed resources. Per the project's thread, it was built by distillation followed by GRPO-style reinforcement learning, and its native context is 262K tokens, which fits our long-context focus. We have no affiliation with the project and have not tested Lambda.

- Project thread (Level1Techs forum): https://forum.level1techs.com/t/turnstone-lambda-or-the-persona-model-series-does-reinforcement-learning/261378
- Model weights: https://huggingface.co/eousphoros/turnstone-lambda-671.2-fp8 (FP8) and https://huggingface.co/eousphoros/turnstone-lambda-671.2-bf16 (BF16)
- Project code: https://github.com/turnstonelabs/turnstone
- Benchmark protocol thread (optional reading): https://forum.level1techs.com/t/asus-expertcenter-pro-et900n-g3-nvidia-dgx-station-gb300-benchmarks/261113

**Compatibility.** Lambda is released as BF16/FP8 for vLLM; we have not found an official GGUF. Our results use Qwen3.8 27B Q4_K_M in Ollama on 24 GB and are not directly comparable. We will test published GGUF quants that load in Ollama on 24 GB once they exist.

**Exactly what we tested:** base model Qwen3.8 27B, as the Ollama library `qwen3.8:27b` (Q4_K_M, model ID 22130167c4c2), runtime Ollama 0.40.21, one 24 GB GPU. Our numbers come from this quant and runtime and are not comparable to FP8 / vLLM-style setups on larger cards.

## Why local: security and confidentiality

Law-firm work carries heightened confidentiality duties: attorney-client privilege, work-product protection, and the professional rules on client confidentiality. Sending client documents to a third-party cloud model raises those duties, and so do questions about the vendor's data retention, use of inputs for training, and staff or system access to what was sent. We have not tried to settle those questions; we avoid them for bulk document work.

- **How the work is split today.** Bulk document processing (extraction, classification, summarization) runs on our own hardware with local models. A cloud AI assistant (Claude Code) orchestrates the work and verifies the local models' output, under the vendor's commercial terms. Local models handle **bulk, mechanical work only**; anything needing judgment, citations or analysis is done by a person.
- **Where we want to go.** Our goal is to move more of the work fully local as local models get more capable. That is the reason for this repo and for our interest in a fine-tune.
- **Why this repo is shaped the way it is.** It contains synthetic data and aggregate scores only. Nothing from a real document, client or matter is included.
- **Testing for you works the same way.** If we run a community checkpoint, we run it in-house on our own tests and report back **scores only**; no document text goes out.
- **What we need from a fine-tune for this setting:**
  - no memorized training data leaking into outputs (names, numbers, passages that were not in the supplied text);
  - predictable refusal or "not stated in the document" behavior instead of fabrication;
  - deterministic, schema-valid JSON so outputs can be checked mechanically.

## Contents

| File | What it is |
|---|---|
| `FINDINGS.md` | Setup, results tables (exact match, thinking on/off, schema effect, quants, Qwen4 and a 125B MoE), eval flaws we found, real-work aggregates, wins/losses/shortfalls |
| `FINETUNE_WISHLIST.md` | What we want from a fine-tune, ranked, and how we would judge a candidate |
| `RUN_YOUR_CHECKPOINT.md` | How to run our synthetic eval on your GGUF in Ollama, scoring rules, and what we can run for you |
| `prompts/EXTRACTION_PROMPT_DEIDENTIFIED.md` | A de-identified copy of the structure of one production extraction prompt |
| `docs/STACK.md` | Our local stack (backend settings, frontend, and how Claude Code orchestrates local models), described generically |
| `eval/` | Synthetic sets (`eval_set_1206_V1`, `hard_set_1207_V1`-`V4`), seeded generators, runner/scorer, a re-scoring script |
| `results/` | Raw CSV results behind every table in `FINDINGS.md` |
| `SCRUB_REPORT.md` | What we scanned for before this repo was committed, and the hit counts |
| `LICENSE.md` | MIT license, copyright Greene Trial Law |

## Headline results (see FINDINGS.md for caveats)

- Hard set, Qwen3.8 27B Q4_K_M, 30 tasks: **23 %** with a plain schema and no thinking, **87 %** with an evidence-first schema and no thinking, **93-97 %** with thinking on.
- 90-task set: 96.7-97.8 % exact with thinking on; Q5_K_XL / Q5_K_M / Q6_K quants did not beat Q4_K_M by more than one task and ran about 3x slower on a 24 GB card (36 vs 115 tok/s).
- Qwen4 35B-A3B (IQ4_XS) ties Qwen3.8 only with thinking on; at Q4_K_M it was worse and spilled to CPU at 64K.
- The biggest single lever was **reasoning room**, not the model or the quant. A tune that achieves thinking-on accuracy at thinking-off cost would help us most.

## Methodology

- **How the sets were built.** Every set in `eval/` is synthetic: invented vendors, invoices, ledgers and short documents, produced by seeded generators (`gen_*.py`) so they can be regenerated. Each task has a machine-checkable gold answer. The hard sets grew in versions (V1 to V4; V4 is 90 tasks, including V3's 30).
- **Scoring.** Temperature 0. A reply is schema-valid if all required keys are present (and doc-type values are in the enum); it is exact if every gold field matches (numbers within 0.01, lists compared sorted). Audit tasks also count false positives. Rules are in `RUN_YOUR_CHECKPOINT.md` section 3.
- **Blind grading.** The synthetic sets are scored by code. Real-document trials (aggregates only here) were graded blind: outputs relabelled with arm letters and graded against a key (`docs/STACK.md`, A/B and blind-grade workflow).
- **Known eval flaws.** Payer/payee wording in V1-V2, a ceiling on V1, two arguable gold labels (DT01, DT06), a reply-length cap that truncates long reasoning, and a small n. Full list: `FINDINGS.md` section 3.3.

## About the CSVs

- `QWEN4_AB_RESULTS_*`: first-round easy set. `peak_ollama_ram_gb` is unreliable (the runner process is not counted); `env_fa` echoes a user environment variable, not the process. In the V2 file, arm prefix `T_` = flash attention on with q8_0 KV cache, `C_` = flash attention off and default f16 KV; `F2_` rows are the 125B Flash-Next test.
- `QWEN_HARD_RESULTS_1207_V1`/`V2`: earlier hard sets. V2 has a payer/payee wording flaw that inflates extraction failures; `..._V2_rescored.csv` and `..._V3_rescored.csv` give a "core" extraction score that ignores the swap. Prefer V3/V4.
- `QWEN_HARD_RESULTS_1207_V4.csv`: the 90-task run behind the latest table. Arm names: `Q38_` Qwen3.8 27B (`Q4KM`, `Q5KXL`, `Q5KM`, `Q6K`), `IQ4_` Qwen4 35B-A3B UD-IQ4_XS; `evid`/`cont` = evidence-first/container-first schema; `low`/`medium`/`xhigh` = thinking level (`medium` is Ollama's `think: true`).
- The `model` column in the CSVs is the Ollama library `qwen3.8:27b` (Q4_K_M, model ID 22130167c4c2), unmodified weights with the library's sampling defaults (temp 1, top_k 20, top_p 0.95). The tag in the CSVs was normalized from our local tag to the library name; the model ID is the same. Our production system prompts are practice-specific, so they are described, not included (see below).

## About the sets

The `.jsonl` files in `eval/` are the scrubbed, authoritative copies. Relative to the runs behind our tables, three invoice/account numbers in the 90-task set were changed (digits only) and one invented vendor name was renamed in Hard V2-V4; the tasks and gold answers are otherwise unchanged and we did not re-run. Regenerating from `gen_*.py` may reproduce the original numbers and name.

## Production prompts

Our real prompts name the firm and its workflow, so they are not in this repo. `prompts/EXTRACTION_PROMPT_DEIDENTIFIED.md` is a rewritten, de-identified copy of the structure of one production extraction prompt (evidence-first schema, enums, output rules). The eval prompts in `eval/` are generic stand-ins that follow the same structure.

## Local models: bulk and mechanical only

We do not use local models for citations, quotations, legal analysis, or any client- or court-facing text. Everything the models produce here is checked by a person before it is relied on.

## Privacy

All text in `eval/` is synthetic (invented vendors, invoices and ledgers). Real-work results appear only as aggregate model scores and failure types; they say nothing about any client, matter or outcome. See `SCRUB_REPORT.md`.

## Related: DAIS Analytics

DAIS Analytics, data analytics for construction defect claims (a separate business venture of David Greene). DAIS is interested in the same local long-context work. DAIS is a separate business from Greene Trial Law; it has its own contact: https://www.daisanalytics.com. Greene Trial Law's contact is below.

## What we can offer

- **More synthetic test sets.** We will build more synthetic legal-style test sets on request.
- **In-house checkpoint testing.** We can run community Qwen3.8 27B fine-tunes (a GGUF that loads in Ollama and fits in 24 GB) in-house against our gold-standard set and our production evaluation criteria, and report scores only (with failure types, never document text). We will also report reproducible failure behaviors in the project's forum thread, which is where its author asks for them.
- **De-identified samples, case by case.** De-identified samples may be available. Each one needs David's personal review and approval before release, nothing from client matters is shared without that, and availability is not guaranteed.

## Contact

To have us run a checkpoint through our tests (aggregate scores only): info@greenetrial.com.
