# Findings: Qwen3.8 27B (and Qwen4 35B-A3B) on bulk document tasks, one 24 GB GPU

Status: **internal, mechanical, not reviewed.** Small samples, one machine, our own synthetic gold answers. Treat every number as a lead, not a benchmark. One task is 3.3 points in the 30-task sets and 1.1 points in the 90-task set, so gaps under about 7 points on 30 tasks are noise.

**Why local (short version).** Client documents carry privilege, work-product and confidentiality duties. Today, bulk document processing (extraction, classification, summarization) runs on our own hardware with local models, while a cloud AI assistant (Claude Code) orchestrates the work and verifies the local models' output, under the vendor's commercial terms. Our goal is to move more of the work fully local as local models get more capable; that is the reason for this repo and for our interest in a fine-tune. We keep this repo to synthetic data and aggregate scores, and would test any checkpoint in-house, reporting scores only. For this setting we need: no memorized data leaking into outputs, predictable "not stated" behavior over fabrication, and deterministic JSON that can be checked mechanically. See the README for the longer version.

All synthetic results below can be reproduced with the files in `eval/` (see `RUN_YOUR_CHECKPOINT.md`). Real-work results are **aggregates only**; the documents behind them are private and are not in this repo.

## 1. Setup

| Item | Value |
|---|---|
| GPU | NVIDIA RTX 3090, 24 GB, driver 591.86 |
| Runtime | Ollama 0.40.21 (llama.cpp runner), Windows 11 |
| Ollama env | `OLLAMA_FLASH_ATTENTION=1`, `OLLAMA_KV_CACHE_TYPE=q8_0`, `OLLAMA_NUM_PARALLEL=1`, `OLLAMA_MAX_LOADED_MODELS=1`, `OLLAMA_KEEP_ALIVE=20m` |
| Context used | 8K and 16K for the eval sets; 64K for production-style jobs |
| Sampling in tests | temperature 0 (the model's own defaults are temp 1, top_k 20, top_p 0.95, which production uses) |
| Baseline model | Qwen3.8 27B (dense), as the Ollama library `qwen3.8:27b` (Q4_K_M, model ID 22130167c4c2). Numbers come from this quant and Ollama 0.40.21 on one 24 GB GPU; they are not comparable to FP8 / vLLM setups on larger cards. |
| Others tested | Qwen3.8 27B UD-Q5_K_XL, UD-Q5_K_M, UD-Q6_K (Unsloth GGUFs); Qwen4 35B-A3B Q4_K_M (Ollama library) and UD-IQ4_XS (Unsloth, imported from merged shards); Qwen3.8-Flash-Next 125B-A6B Q4_K_M |

Memory and speed (peak VRAM in GB, median generation tok/s, 100% GPU unless stated):

| Model / quant | 8K | 16K | 64K | tok/s |
|---|---|---|---|---|
| Qwen3.8 27B Q4_K_M | ~19-21 | 20-22 | ~17 GB reported by `ollama ps` with q8_0 KV, 100% GPU | 91-117 |
| Qwen3.8 27B UD-Q5_K_M | - | 22.6 | not tested | 37 |
| Qwen3.8 27B UD-Q5_K_XL | - | 22-22.3 | not tested | 36 |
| Qwen3.8 27B UD-Q6_K | - | 23.3 | not tested | 35 |
| Qwen4 35B-A3B Q4_K_M | 23.6 | 23.6 (40% CPU spill when FA off) | spills, ~36 GB | 73-87 |
| Qwen4 35B-A3B UD-IQ4_XS | 20-21 | 20-21 | fits | 74-108 |
| Qwen4 35B-A3B Q6_K (imported GGUF) | 23.4 | 23.5 | - | 47-52 (55/45 CPU/GPU) |
| Qwen3.8-Flash-Next 125B Q4_K_M | 23.3 | 23.3 | - | 8.6-8.8 (82% on CPU) |

Why the Q5/Q6 27B quants run at roughly a third of the speed of Q4_K_M even though `ollama ps` shows 100% GPU: we do not know; we did not investigate (weight size close to the 24 GB limit, or the quant kernels, are guesses).

## 2. Easy set (24 tasks + 6 padded copies = 30 runs): extraction, classification, summaries, JSON schema enforced, thinking off

| Arm | exact match | tok/s | note |
|---|---|---|---|
| Qwen3.8 27B Q4_K_M, 8K / 16K | 80 / 83 % | 91 | 100% GPU |
| Qwen4 Q4_K_M, 8K / 16K | 63-67 % | 77-87 | weakest quant here |
| Qwen4 UD-IQ4_XS, 8K / 16K | 80-83 % | 74-86 | ties Qwen3.8 |
| Qwen4 Q6_K | 80-83 % | 47-52 | 55% on CPU, no accuracy gain |
| Flash-Next 125B Q4_K_M | 70 % | 8.7 | ~10x slower, 10-13 points lower |

Flash attention on/off and KV q8_0 vs f16 changed accuracy by at most one task. They matter for fit (Qwen4 Q4_K_M at 16K spilled 40% to CPU only in the f16/no-FA control).

## 3. Hard sets (V1 to V4): classification, arithmetic extraction, ledger audits

Each hard set has three kinds of task: **doc_type** (classify the outermost document into an enum), **extract** (fields plus computed values such as due date, discounted/taxed net total, past-due flag), **audit** (return a list of flags: weekend payments, duplicate invoice numbers, per-vendor budget overruns; some tasks have an empty correct list, which tests false positives). Scoring is exact match on all gold fields; schema-valid is tracked separately.

### 3.1 Reasoning room is the dominant factor (Hard V3, 30 tasks, 16K, temp 0)

| Arm | exact | doc_type | extract | audit (false flags) |
|---|---|---|---|---|
| Qwen3.8 plain schema, thinking OFF | **23 %** | 60 | 0 | 10 % (77) |
| Qwen3.8 evidence-first schema, thinking OFF | **87 %** | 80 | 90 | 90 % (0) |
| Qwen3.8 plain schema, thinking ON | **93 %** | 80 | 100 | 100 % (0) |
| Qwen3.8 evidence-first, thinking ON | **97 %** | 90 | 100 | 100 % (0) |
| Qwen4 IQ4_XS plain, thinking OFF | 27 % | 50 | 20 | 10 % (43) |
| Qwen4 IQ4_XS evidence-first, thinking OFF | 73 % | 40 | 80 | 100 % (0) |
| Qwen4 IQ4_XS plain / evidence-first, thinking ON | 97 % / 97 % | 90 | 100 | 100 % (0) |

"Evidence-first" means the JSON schema starts with a free-text `_reasoning` field, before the answer fields, and the prompt asks the model to quote the text it relies on. In Hard V1 the same trick raised Qwen3.8 from 70 % to 90 % and cut audit false positives from 8 to 0, at about 300 output tokens instead of about 40.

Cost: thinking-on arms emit 5-20x more output tokens (mean 670-870 tokens vs 39) but still finish in seconds per document locally.

### 3.2 Hard V4 (90 tasks = V3's 30 plus 60 new), all arms thinking ON unless noted, 16K, 100% GPU

| Model (quant) | schema | variant, think level | exact | doc_type | tok/s | peak VRAM |
|---|---|---|---|---|---|---|
| Qwen3.8 Q4_K_M | 100 | evidence-first, medium | 96.7 | 90.0 | 114 | 22.3 |
| Qwen3.8 Q4_K_M | 100 | container-first, medium | 96.7 | 90.0 | 116 | 20.1 |
| Qwen3.8 Q4_K_M | 100 | evidence-first, **low** | **97.8** | 93.3 | 117 | 22.1 |
| Qwen3.8 Q4_K_M | 98.9 | evidence-first, **xhigh** | 94.4 | 90.0 | 105 | 22.1 |
| Qwen3.8 UD-Q5_K_XL | 98.9 | evidence-first, medium | 97.8 | 100 | 36 | 22.3 |
| Qwen3.8 UD-Q5_K_XL | 98.9 | container-first, medium | 95.6 | 93.3 | 36 | 21.9 |
| Qwen3.8 UD-Q5_K_M | 100 | evidence-first / container-first, medium | 95.6 / 95.6 | 90.0 / 90.0 | 37 | 22.6 |
| Qwen3.8 UD-Q6_K | 100 | evidence-first / container-first, medium | 96.7 / 95.6 | 90.0 / 86.7 | 35 | 23.3 |
| Qwen4 UD-IQ4_XS | 100 | evidence-first / container-first, medium | 96.7 / 93.3 | 90.0 / 80.0 | 108 | 20.5-20.9 |

Reading: no higher quant beat Q4_K_M by more than one task (1.1 points), and Q5/Q6 cost about two thirds of the speed. Thinking "low" matched "medium"; "xhigh" was slightly worse, with an empty reply and a truncated reply (a 6000-token output cap) and two audit false positives. A "container-first" schema (analyze the outermost document before choosing `doc_type`) did not beat plain evidence-first.

### 3.3 Eval flaws we found (all ours, not the models')

1. **Payer/payee text (Hard V1-V2):** the task text used an arrow ("A -> B") that models read as payment direction; payer and payee were swapped in up to 7 of 10 extraction tasks. Fixed in V3/V4 ("Invoice from (seller)" / "Bill to (buyer)"). Zero swaps after the fix. Use V3 or V4 only; V1/V2 extraction numbers are not comparable.
2. **Ceiling:** V1 saturates at 100 % with thinking on, so it cannot separate models. V3/V4 still have headroom on doc_type only.
3. **Arguable gold:** DT01 (an email that forwards an invoice; gold = letter) and DT06 (a lunch menu with a TOTAL line; gold = other). The remaining thinking-on misses in V3 are exactly these two, so they are partly gold-design issues.
4. **Truncation:** early runs capped non-thinking output at 1500 tokens and thinking output at 6000; an evidence-first reasoning field can hit the cap (one IQ4_XS and one Q5_K_XL truncation). The cap is a harness setting, not a model limit.
5. **Harness:** thinking-on arms do not send the Ollama `format` (JSON schema) field, because in earlier runs `format` plus thinking returned an empty reply; the schema goes in the prompt and the JSON is parsed from the reply. One streaming request hung for 25 minutes with the GPU idle; the runner now has a 420-second socket timeout. `peak_ollama_ram_gb` in the first CSVs is unreliable and `env_fa` echoes a user variable, not the process (see README, "About the CSVs").

## 4. Real-work trials (documents private; aggregates and failure types only)

These used the same prompts and models on real practice documents (triage of messages, extraction of dated and dollar items, ledger audits, summaries, a 64K-token document recall task, a hallucination trap). Graded blind by a human. No text, names or identifiers are shared.

- Qwen3.8 27B beat Qwen4 Q4_K_M on extraction/triage (45/45 vs 41/45 on one blind grade; 43/53 vs 34/53 for Qwen4 IQ4_XS on another) and on ledger audit false positives (0 vs about 38-40 false flags). Qwen4 was better only on summary coverage.
- On one blind prompt-quality set (including a hallucination trap and long context), Qwen4 Q4_K_M had 9 clean answers and Qwen3.8 6. Qwen3.8's three losses were outputs cut off by a 1500-token cap; after rerunning at 4000 tokens accuracy was equal, with no hallucinations either way. Lesson: report cap-induced losses separately.
- Both models produced `doc_type` values outside the allowed enum on real documents. Fixable with a prompt change, not yet done.
- Qwen3.8 and Qwen4 Q4_K_M passed the hallucination trap. Qwen4 IQ4_XS, thinking off, invented a fact in one summary.
- A 64K-token recall task scored 6/6 for all three tested models (Qwen3.8, Qwen4 Q4_K_M, Qwen4 IQ4_XS). Qwen4 Q4_K_M spilled to CPU at 64K (about 36 GB); IQ4_XS fit.
- We have **no systematic quality measurement beyond 16K on synthetic tasks**, and no long-context test that measures degradation as length grows. This is the biggest gap in our own testing.

## 5. Wins, losses, shortfalls

Wins
- Qwen3.8 27B at Q4_K_M fits 24 GB with 64K context (q8_0 KV, FA on) at 90-117 tok/s.
- With an evidence-first schema and/or thinking on, 93-98 % exact match on hard classification/arithmetic/audit tasks; computed fields (due dates, discounted/taxed totals) are 100 % with thinking on.
- Schema-valid output is 100 % with Ollama's `format` constraint in nearly all arms.
- Zero false flags on audit tasks once reasoning room is given; no invented facts in the real-work hallucination trap.

Losses
- Without any reasoning room (plain schema, thinking off), the same model drops to 23-27 % on the hard sets, with 77 false audit flags in 30 tasks.
- Higher quants (Q5/Q6) did not help and run about 3x slower here.
- `format` (constrained JSON) plus thinking can return an empty reply in Ollama, so thinking arms cannot use constrained decoding.
- "xhigh" thinking is worse than "low"/"medium" at our task sizes, and costs more tokens.

Shortfalls to fix with tuning (see `FINETUNE_WISHLIST.md`)
- Reasoning cost: 600-900 output tokens per simple document when thinking is on.
- Doc-type of the *outermost* document when invoices are quoted or forwarded inside letters, faxes or emails.
- Enum adherence on real, messy documents.
- No measured quality curve past 16K.

Local models are used here for **bulk, mechanical work only** (labeling, extraction, flagging). They are not used for citations, quotations, legal analysis, or any client- or court-facing text.
