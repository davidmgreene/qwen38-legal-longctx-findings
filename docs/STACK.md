# Our local stack, and how we use Claude Code to run it

Status: draft for review; internal, mechanical, not reviewed. This describes the pattern, not our deployment: names, addresses, ports, paths and scheduled-job details are deliberately left out.

## 1. Backend: Ollama on llama.cpp

- **Runtime:** Ollama 0.40.21 (its llama.cpp runner), one NVIDIA 24 GB GPU, Windows.
- **Models**
  - Default for everything: Qwen3.8 27B, dense, Q4_K_M (stock weights, our own tag).
  - A second role: Unsloth Qwen4 35B-A3B UD-IQ4_XS, kept for long (64K) manual summaries with thinking on. Qwen4 at Q4_K_M was dropped: weaker on our tasks and it spills to CPU at 64K.
  - Higher Qwen3.8 quants (Q5, Q6) were tested and removed: no accuracy gain, about a third of the speed (see `FINDINGS.md`).
- **Server settings (all four matter)**
  - `OLLAMA_FLASH_ATTENTION=1`
  - `OLLAMA_KV_CACHE_TYPE=q8_0` (we avoid `q4_0` KV on principle because of the accuracy risk; we have not measured it)
  - `OLLAMA_NUM_PARALLEL=1`
  - `OLLAMA_MAX_LOADED_MODELS=1`
  - Gotcha 1: on Windows, set the variable at **both** user and machine scope. The machine scope needs an elevated shell; a mismatch left the server running with the old value until someone set both.
  - Gotcha 2: the tray app respawns the server with its **own** environment. Restarting only the server process from a shell brings it back with a stale or different environment. Stop both the tray app and the server, set the environment explicitly in the same command that starts them, then check the server log's printed config.
- **Per-request load settings**
  - `keep_alive`: 10 to 20 minutes for batches; `0` to unload immediately when you need the GPU back (or `ollama stop <model>`).
  - `num_ctx` per job (8K / 16K for eval sets; 64K for long documents), not a global default, so a small job does not reserve a big KV cache. Changing `num_ctx` or the loaded model forces a reload, so keep jobs on one model and one context where you can.
- **VRAM and spill (24 GB card, flash attention on, KV q8_0)**

| Model | 16K context | 64K context | Note |
|---|---|---|---|
| Qwen3.8 27B Q4_K_M | 20-22 GB peak, 100% GPU | ~17 GB reported, 100% GPU | 90-117 tok/s |
| Qwen3.8 27B Q5_K_M / Q5_K_XL / Q6_K | 22-23 GB, 100% GPU | not tested | ~35-37 tok/s |
| Qwen4 35B-A3B IQ4_XS | 20-21 GB, 100% GPU | fits | 74-108 tok/s |
| Qwen4 35B-A3B Q4_K_M | 23.6 GB; spills 40% to CPU without flash attention | spills (~36 GB) | 73-87 tok/s |
| Qwen4 Q6_K (imported) | 23.5 GB, 55/45 CPU/GPU | - | ~50 tok/s |
| Flash-Next 125B-A6B Q4_K_M | 23.3 GB, ~82% on CPU | - | ~9 tok/s |

- **Importing a sharded Hugging Face GGUF** (Ollama's pull cannot fetch multi-file GGUFs): download every shard and verify the published SHA-256 of each; get a llama.cpp build that includes `llama-gguf-split`; merge with `llama-gguf-split --merge <first-shard> <merged.gguf>`; write a Modelfile with `FROM <merged.gguf>`; run `ollama create <tag> -f Modelfile`; then test that it loads, generates coherent text, and fits at your context. A new architecture needs a runtime that supports it; ours loaded on 0.40.21.
- **Parked / untested** (flags exist in a CPU llama.cpp build we checked with `--help` only; none was run): `llama-server` with MTP speculative decoding, `--n-cpu-moe` / expert offload for MoE models, Engram / `--ple` placement. Ollama itself has no expert-offload switch. Treat any speed or accuracy claim for these as unverified until you measure it.

## 2. Frontend: Open WebUI

A browser chat interface in front of the same Ollama server. Generic notes only:
- Tool servers are granted per user group.
- Public signup is disabled.
- Admin caveat: **administrators can read all users' chats.** If you need real separation between users, use separate instances.

## 3. Claude Code as the orchestrator

This is the pattern we think is most reusable.

**Where the work runs.** Bulk document processing (extraction, classification, summarization) runs on our own hardware with local models. A cloud AI assistant (Claude Code) orchestrates the work and verifies the local models' output, under the vendor's commercial terms. Our goal is to move more of the work fully local as local models get more capable.

**Division of labor**
- **Claude Code** plans, writes the scripts, drives the runs, verifies results, and does anything that needs judgment or citations.
- **Local models** (through an Ollama MCP bridge exposing three operations: generate, embed, and structured JSON constrained by a schema) do **bulk, mechanical** work only: at least about 15 similar items to label, extract, or flag; single-document summaries; format conversion; embeddings.
- **Never sent to a local model:** citations, quotations, legal analysis, anything client- or court-facing, or work needing cross-document synthesis. Below roughly 15 items the setup and verification cost exceeds the saving, so Claude does small jobs itself.
- **Verification:** every local result is validated against its schema; controls (a known-positive and a known-negative item) run first and abort the job if mislabelled; quoted phrases the model returns are kept only if they appear verbatim in the source text; counts and arithmetic are rechecked in code.

**A/B and blind-grade workflow (how this repo's numbers were produced)**
1. Claude builds a synthetic eval set with machine-checkable gold answers (no real documents) and a seeded generator so it is reproducible.
2. Claude writes the runner and drives all arms (model x quant x context x schema x thinking) through a script, one model loaded at a time, logging per-task output plus tokens/s, time to first token, peak VRAM and the CPU/GPU split.
3. For real-document trials, outputs are relabelled with arm letters (A/B/C) and graded blind against a key. Lessons: a results file that names the model defeats the blinding; separate losses caused by output caps from true errors and rerun with a larger cap; compare arms on the same documents only.
4. Fix the eval when the eval is wrong. Our payer/payee wording flaw looked like a model weakness until we checked.

**GPU contention lessons**
- Background jobs (a scheduled ingest, a keep-warm probe, a recurring batch job) reload their own model whenever it is missing. A running test will be evicted with `MAX_LOADED_MODELS=1`, and the test's numbers get polluted.
- Fix: a **hold file** that every GPU job checks first. It holds an owner process id and an expiry time, and the job skips the run only while the owner is alive and the time has not passed; a crashed test therefore cannot freeze everything forever. The jobs must be written to honor it, and some were not: they reloaded the model anyway until patched. Verify by watching the server log for unexpected loads, not by assuming.
- Always unload when done: `keep_alive: 0` or `ollama stop`, and remove the hold file in a `finally` block.
- A stalled streaming request can leave the GPU idle for a long time: use a socket timeout (we use 420 s) and a watchdog on the output log.
- Do not run a test while anything else is using the same GPU.

**Prompt findings (details and numbers in `FINDINGS.md`)**
- **Reasoning room is the biggest lever.** Plain schema, thinking off: 23-27% exact match on our hard set. Evidence-first schema (a `_reasoning` field before the answers) with thinking off: 73-87%. Thinking on: 93-97%.
- **Thinking level:** low matched medium; the highest level was slightly worse and cost more tokens.
- **Constrained JSON plus thinking:** in Ollama this has returned empty replies, so for thinking runs we put the schema in the prompt and parse the JSON from the reply.
- **Quote-the-text instruction** inside the reasoning field cut false positives on audit-style flagging from dozens to zero.
