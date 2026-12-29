"""Reproducible size comparison; optional actual tokenizer counts."""
import argparse, csv, json, random
from pathlib import Path
from codec import dump, pack, unpack
SIZES = (1, 4, 16, 64, 128)
FAMILIES = ("uniform", "sparse", "nested", "wide_unique", "short_keys")
SEEDS = (7, 19, 31, 43, 59, 71, 83, 97)

def generate(family, n, seed):
    rng = random.Random(seed)
    result = []
    for i in range(n):
        r = {"record_id": i, "status": rng.choice(["ok", "failed"]),
             "duration_ms": rng.randrange(1, 2000),
             "resource_name": rng.choice(["catalog", "ledger", "invoice", "café"])}
        if family == "sparse":
            for k in ["error_message", "retry_count", "owner_name", "trace_id"]:
                if rng.random() < .35:
                    r[k] = rng.choice([None, 0, "timeout", False])
        elif family == "nested":
            r["metadata"] = {"path": f"/job/{i}", "flags": [True, None, "a,b|c"]}
        elif family == "wide_unique":
            r = {f"key_{i}_{j}": rng.randrange(10000) for j in range(4)}
        elif family == "short_keys":
            r = {"i": i, "x": rng.randrange(10)}
        result.append(r)
    return result

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--output", default="results.csv")
    p.add_argument("--tokenizer", help="optional tiktoken encoding name; requires installed tiktoken")
    args = p.parse_args()
    enc = None
    if args.tokenizer:
        import tiktoken
        enc = tiktoken.get_encoding(args.tokenizer)
    rows = []
    for family in FAMILIES:
        for n in SIZES:
            for seed in SEEDS:
                data = generate(family, n, seed)
                baseline = dump(data)
                for method in ["minified", "sparse", "adaptive"]:
                    payload = data if method == "minified" else pack(data, method)
                    encoded = dump(payload)
                    # Canonical comparison ignores object-key order but preserves serialized value types.
                    equal = json.dumps(unpack(json.loads(encoded)), sort_keys=True, ensure_ascii=False) == json.dumps(data, sort_keys=True, ensure_ascii=False)
                    assert equal
                    rows.append(dict(family=family,n=n,seed=seed,method=method,
                                     bytes=len(encoded.encode("utf-8")),baseline_bytes=len(baseline.encode("utf-8")),
                                     exact=int(equal),encoding="raw" if isinstance(payload,list) else payload["format"],
                                     tokens=len(enc.encode_ordinary(encoded)) if enc else "",
                                     baseline_tokens=len(enc.encode_ordinary(baseline)) if enc else "",
                                     tokenizer=args.tokenizer or "not_measured"))
    with Path(args.output).open("w", newline="", encoding="utf-8") as f:
        w=csv.DictWriter(f, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
    for family in FAMILIES:
        print(family)
        for method in ["sparse", "adaptive"]:
            group=[r for r in rows if r["family"]==family and r["method"]==method]
            saving=1-sum(r["bytes"] for r in group)/sum(r["baseline_bytes"] for r in group)
            print(f" {method}: {100*saving:.2f}% byte reduction, {sum(r['bytes']>r['baseline_bytes'] for r in group)} expansions")
    print(f"{len(rows)} exact round trips")
if __name__ == "__main__":
    main()
