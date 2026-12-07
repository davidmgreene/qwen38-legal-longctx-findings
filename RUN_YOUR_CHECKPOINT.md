# Run the eval on your own checkpoint

Everything here is synthetic text with machine-checkable answers. Python 3 standard library only; Ollama running locally; an NVIDIA GPU is optional (the runner polls `nvidia-smi` if it is there and ignores failures).

## 1. Load a checkpoint into Ollama

You need a GGUF that Ollama can load. Put it next to a `Modelfile`:

```
FROM ./my-checkpoint.gguf
PARAMETER temperature 0
```

```
ollama create my-checkpoint -f Modelfile
```

(For Qwen3.8 you will likely also want the template/renderer settings from the base model. We use Ollama's built-in `RENDERER qwen3.8` and `PARSER qwen3.5`; copy them from `ollama show <base> --modelfile` if your import does not inherit them. Our base is the stock 27B at Q4_K_M with sampling temperature 1, top_k 20, top_p 0.95, presence_penalty 0, repeat_penalty 1; the eval itself forces temperature 0.)

## 2. Run the 90-task hard set (Hard V4)

From the `eval/` folder:

```
python run_hard_1207_V4.py <model> <num_ctx> <arm-label> <variant> <think>
```

- `<model>`: the Ollama tag, e.g. `my-checkpoint`
- `<num_ctx>`: we used 16384
- `<arm-label>`: any name; it names the log file and the CSV row
- `<variant>`: `plain` (schema only), `evid` (adds a leading `_reasoning` field), or `cont` (container-first for doc-type tasks)
- `<think>`: `0` off, `1` on, or `low` / `medium` / `xhigh` (levels, where the model supports them)

The runner writes one CSV row to `QWEN_HARD_RESULTS_1207_V4.csv` (appended in the current directory) and a per-task JSONL log to `hard4_logs_1207/<arm-label>.jsonl` (gold answer, parsed answer, raw reply, token counts, finish reason). Set `OLLAMA_URL` if Ollama is not at `http://localhost:11434`.

Recommended arms (what we ran for the base model):

| Arm | variant | think |
|---|---|---|
| plain, no reasoning | `plain` | `0` |
| evidence-first, no thinking | `evid` | `0` |
| plain, thinking | `plain` | `1` |
| evidence-first, thinking | `evid` | `1` |
| thinking low / xhigh | `evid` | `low` / `xhigh` |

Columns in the CSV: schema-valid %, exact-match %, per-kind exact % (doctype / extract / audit), audit false-positive count, median tokens/s, median time to first token, peak VRAM (GB), the CPU/GPU split from `ollama ps`, and counts of empty and truncated replies.

## 3. Scoring rules (in `score()` inside the runner)

- Schema-valid: all required keys present and, for doc-type tasks, the value is in the enum.
- Exact: every gold field equals the reply (numbers within 0.01; lists compared sorted).
- Audit false positives: items the model flagged that are not in the gold list.
- Thinking arms send no `format` field (see FINDINGS 3.3 item 5) and parse the JSON out of the reply. Non-thinking arms use `format` with the task schema and `num_predict` 1500; thinking arms use `num_predict` 6000.

## 4. Smaller sets and generators

- `eval_set_1206_V1.jsonl` (24 tasks + 6 padded copies, run with `run_ab_1206_V2.py <model> <num_ctx> <arm-label>`): extraction, classification and summaries; saturated, useful as a smoke test.
- `hard_set_1207_V1..V3.jsonl`: earlier hard sets. **V1 and V2 have known flaws**; use V3 or V4 (V4 contains V3's 30 tasks plus 60 new ones; `hard_set_1207_V4_new60.jsonl` is the new 60 alone).
- Generators (`gen_*.py`) are seeded, so the sets are reproducible.
- `rescore_hard3_1207_V1.py` re-scores V3 logs ignoring a payer/payee swap flaw (now fixed in V3/V4; kept for the record).

## 5. Known eval flaws (also in FINDINGS 3.3)

Two doc-type golds are arguable (DT01, DT06). V1/V2 payer/payee text was ambiguous. The harness caps replies (1500 / 6000 tokens), so a long `_reasoning` field can truncate. n is small.

## 6. What we can run for you

Send a GGUF (that loads in Ollama and fits in about 24 GB with a 16K context) and we will run it through our **production test suite** on our hardware and send back **aggregate scores only**: exact-match by task kind, schema-valid %, false-positive counts, token/speed/VRAM numbers, and a count of failure types. No client documents, text, or identifiers leave the practice, and none of the real-work test material is shared. Contact: info@greenetrial.com.

Beyond that:

- We will build more synthetic legal-style test sets on request.
- We can run community Qwen3.8 27B fine-tunes (a GGUF that loads in Ollama and fits in 24 GB) in-house against our gold-standard set and our production evaluation criteria, and report scores only (with failure types, never document text). We will also report reproducible failure behaviors in the project's forum thread (Turnstone Lambda: link in the README), which is where its author asks for them.
- De-identified samples may be available case by case. Each one needs David's personal review and approval before release; nothing from client matters is shared without that, and availability is not guaranteed.
