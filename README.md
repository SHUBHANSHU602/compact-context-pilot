# Compact Context Pilot

## Adaptive lossless encoding for structured agent-tool outputs

**Status:** AI-assisted exploratory research artifact, created 30 December 2026. Not peer reviewed. Independently reproduce and extend before citing as personal research. The experiments below were executed locally; no LLM or API was called.

### Research question
Can a reversible representation reduce the serialized size of arrays of structured tool-result records without losing information, and when does its metadata overhead outweigh the reduction?

### Design
Compare three encodings on identical input:
1. Minified JSON array (strong whitespace-free baseline).
2. Sparse table: a shared sorted key dictionary, a hexadecimal presence mask per row and values for present fields. Explicit JSON null and missing keys remain distinct.
3. Adaptive encoder: choose the smallest complete UTF-8 representation among raw minified JSON, sparse table and a uniform table (only when all keys are identical). Payloads are self-describing as either an array or a tagged object.

The adaptive method has a trivial size bound by construction: raw is always a candidate. This is a format-engineering pilot, not a proof of a novel compression algorithm. It preserves JSON values, array order and field presence, not original whitespace or object key order.

### Reproduce
Python 3.10+; no external dependencies for the measured experiment.

```bash
python -m unittest discover -v
python benchmark.py --output results.csv
```

An optional actual token-count experiment is supported but was **not run** here:
```bash
python -m pip install tiktoken
python benchmark.py --tokenizer cl100k_base --output token-results.csv
```

Record tokenizer/version separately; count payload only (not decoder instructions, chat wrappers or API caching). Byte counts are not token counts, not latency and not billing.

### Experimental setup
Five input families (uniform fields, sparse optional fields, nested values, disjoint per-record keys, short keys), five batch sizes (1, 4, 16, 64, 128), eight pseudorandom seeds. 200 synthetic batches × 3 encodings = 600 observations. Every representation is JSON-decoded, unpacked and canonically compared to its input. Family-level byte reduction is computed as 1 - sum(encoded bytes)/sum(baseline bytes), not the unweighted average of percentages. The raw observations are in `results.csv`.

### Measured results
| Family | Unconditional sparse | Adaptive | Adaptive expansions |
|---|---:|---:|---:|
| Uniform | 56.10% | 64.15% | 0/40 |
| Sparse | 57.71% | 57.91% | 0/40 |
| Nested | 39.17% | 44.49% | 0/40 |
| Disjoint keys | -84.15% | 0.00% | 0/40 |
| Short keys | 6.30% | 47.79% | 0/40 |

- Adaptive pooled UTF-8 reduction: **44.56%** on these constructed batches; the pooled result is dominated by larger payloads and is not a representative estimate for real agents.
- 80/200 adaptive batches selected uncompressed JSON.
- All 600 exact round-trip comparisons passed, including baseline; four unit tests also passed.
- The unconditional sparse encoder expanded all 40 disjoint-key batches. This is the negative control demonstrating why a fallback matters.

### Threats to validity
Synthetic datasets favor repeated field names; real agent traces may be nested, heterogeneous or already compressed. A model may not understand the mask representation; machine decoding fidelity does not establish model comprehension. Decoder instructions and their token overhead, runtime/latency, competing formats, API tokens and reasoning accuracy remain unmeasured. The adaptive selector compares serialized byte length, which need not minimize token count. No claim of novelty or state-of-the-art performance is made.

### Next experiment (not executed)
Collect consented/anonymized tool outputs from multiple tasks, reserve a held-out set, compare minified JSON and TOON under identical prompt templates, measure actual tokenizer counts for at least two encodings and run paired model question-answering trials with exact-answer/citation scoring. Report per-task token costs, confidence intervals, decoding failures and workloads with regressions.

### Related work
- Tokrim (devxdh): https://github.com/devxdh/tokrim — CLI output filtering and agent-level benchmark inspiration; this pilot neither copies its implementation nor reproduces its claims.
- Jiang et al., LLMLingua (2023): https://arxiv.org/abs/2310.05736 — model-based prompt compression; different from this lossless structural approach.
- TOON format benchmarks: https://github.com/toon-format/toon/blob/main/docs/guide/benchmarks.md — relevant competing structured representation requiring a future direct comparison.

### Provenance
The initial code, synthetic data generator, experimental design, results interpretation and this note were prepared with ChatGPT assistance. Results are from the included deterministic harness, not fabricated model runs. The repository owner should rerun and personally review the artifact before describing individual contributions.
