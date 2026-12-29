"""Lossless, JSON-only packing for batches of tool records."""
import json

def dump(value):
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False, allow_nan=False)

def size(value):
    return len(dump(value).encode("utf-8"))

def pack(records, strategy="adaptive"):
    if not isinstance(records, list) or not all(isinstance(r, dict) for r in records):
        raise ValueError("Expected a list of JSON objects")
    keys = sorted({k for row in records for k in row})
    # Presence mask distinguishes absent keys from explicit null values.
    sparse = {"format": "mask-v1", "keys": keys,
              "rows": [[format(sum(1 << i for i, k in enumerate(keys) if k in r), "x"),
                        [r[k] for k in keys if k in r]] for r in records]}
    if strategy == "sparse":
        return sparse
    uniform = None
    if all(set(r) == set(keys) for r in records):
        uniform = {"format": "table-v1", "keys": keys,
                   "rows": [[r[k] for k in keys] for r in records]}
    if strategy != "adaptive":
        raise ValueError("Unknown strategy")
    candidates = [records, sparse] + ([uniform] if uniform is not None else [])
    return min(candidates, key=size)

def unpack(payload):
    if isinstance(payload, list):
        return payload
    keys = payload["keys"]
    if len(keys) != len(set(keys)) or not all(isinstance(k, str) for k in keys):
        raise ValueError("Invalid keys")
    out = []
    for row in payload["rows"]:
        if payload["format"] == "table-v1":
            if len(row) != len(keys):
                raise ValueError("Wrong row width")
            out.append(dict(zip(keys, row)))
        elif payload["format"] == "mask-v1":
            mask, vals = row
            bits = int(mask, 16)
            if bits < 0 or bits >> len(keys) or bits.bit_count() != len(vals):
                raise ValueError("Invalid presence mask")
            out.append(dict(zip((k for i,k in enumerate(keys) if bits & (1 << i)), vals)))
        else:
            raise ValueError("Unknown encoding")
    return out
