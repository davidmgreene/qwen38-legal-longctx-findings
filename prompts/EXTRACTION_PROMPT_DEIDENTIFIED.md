# De-identified extraction prompt (structure of a production prompt)

Status: internal, mechanical, not reviewed. This is a rewritten, de-identified copy of the *structure* of one production extraction prompt: copy line items from a printed statement into JSON. Field names are generic, nothing here names a firm, client, vendor, case or workflow, and the example is invented. It is not a verbatim copy of anything in production. Local models are used for this kind of bulk, mechanical copying only; a person checks the output.

## Settings we run it with

- Model: Qwen3.8 27B Q4_K_M, Ollama, flash attention on, KV cache q8_0.
- `num_ctx` 16384 to 65536 (the longer statements need the larger value), `num_predict` 6000, temperature 0.
- Constrained JSON (`format` = the schema below) when thinking is **off**. When thinking is **on**, do not send `format` (it has returned empty replies together with thinking); put the schema in the prompt and parse the JSON from the reply.

## Prompt (system + user)

```
You copy data from one printed statement into JSON. Mechanical copying only: do not
add, total, round, correct, infer, or reorder anything.

Rules
1. Copy every line item exactly as printed (same spelling, same digits, same date format).
2. If a field is not printed on that line, return an empty string for it. Never guess.
3. printed_total is the grand total exactly as printed on the document. Do not compute it.
4. If a value is unreadable or cut off, copy what you can read and set "legible" to false for that line.
5. Do not merge or split lines. Keep the order of the page.
6. Before the answer fields, write brief working in "_reasoning": quote the exact text of
   anything ambiguous (a smudged digit, a line that could be a subtotal, a continuation line)
   and say which way you resolved it and why. Keep it under 150 words.
7. Return only the JSON object.
```

## Output schema (evidence-first: `_reasoning` is the first key)

```json
{
  "type": "object",
  "required": ["_reasoning", "document_kind", "printed_total", "lines"],
  "properties": {
    "_reasoning": {"type": "string"},
    "document_kind": {"type": "string", "enum": ["invoice", "statement", "ledger", "receipt", "other"]},
    "reference_number": {"type": "string"},
    "statement_date": {"type": "string"},
    "printed_total": {"type": "string"},
    "lines": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["ref", "date", "amount", "description", "legible"],
        "properties": {
          "ref": {"type": "string"},
          "date": {"type": "string"},
          "amount": {"type": "string"},
          "description": {"type": "string"},
          "legible": {"type": "boolean"}
        }
      }
    }
  }
}
```

## Invented example (not from any real document)

Input text:

```
Birch Plumbing - Statement 4417
Date: 2026-03-14
1  2026-03-02  Labor (2 hrs)        $180.00
2  2026-03-02  Copper fittings       $64.50
3  2026-03-09  Haul-away             $25.00
TOTAL DUE: $269.50
```

Expected output shape:

```json
{"_reasoning": "Three numbered lines and a printed total; no ambiguous digits.",
 "document_kind": "statement", "reference_number": "4417", "statement_date": "2026-03-14",
 "printed_total": "$269.50",
 "lines": [
  {"ref": "1", "date": "2026-03-02", "amount": "$180.00", "description": "Labor (2 hrs)", "legible": true},
  {"ref": "2", "date": "2026-03-02", "amount": "$64.50", "description": "Copper fittings", "legible": true},
  {"ref": "3", "date": "2026-03-09", "amount": "$25.00", "description": "Haul-away", "legible": true}]}
```

## What we check afterwards (outside the model)

- Sum of the copied `amount` values against `printed_total` in code; a mismatch is flagged for a person, never silently fixed.
- Every returned `description` must appear in the source text; lines that do not are dropped and flagged.
- Controls: one known-good statement and one document with no line items run first, and the batch stops if either is wrong.
