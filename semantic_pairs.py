"""Optional offline ONNX retrieval of multilingual paragraph candidates."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
REVISION = "e8f8c211226b894fcb81acc59f3b34ba3efd5f42"
GRAPH = "onnx/model_quint8_avx2.onnx"
VOCAB = "tokenizer.json"
PINS = {
    GRAPH: (118453870, "98a01d88b7de996cdea58c32ca71208c09968d143798814b2ea09d3439dc334f"),
    VOCAB: (9081518, "2c3387be76557bd40970cec13153b3bbf80407865484b209e655e5e4729076b8"),
}
MAX_INPUT = 16 * 1024 * 1024
TOKEN_LIMIT = 128
TOP = 3


def _hashes(rows):
    if not isinstance(rows, list) or not 1 <= len(rows) <= 240:
        raise ValueError("Expected 1 to 240 paragraphs on each side.")
    result = []
    for row in rows:
        if not isinstance(row, str) or not row.strip() or len(row) > 2000:
            raise ValueError("Each paragraph must contain text and at most 2000 characters.")
        try:
            result.append(hashlib.sha256(row.encode("utf-8")).hexdigest())
        except UnicodeEncodeError:
            raise ValueError("Malformed Unicode paragraph.") from None
    return result


def _model_bytes(root, name):
    size, digest = PINS[name]
    try:
        with (Path(root) / name).open("rb") as stream:
            data = stream.read(size + 1)
    except (OSError, TypeError, ValueError):
        raise RuntimeError(f"Cannot read {name}. See SEMANTIC.md for the expected model directory.") from None
    if len(data) != size or hashlib.sha256(data).hexdigest() != digest:
        raise RuntimeError(f"Unexpected bytes in {name}. Verify the model revision in SEMANTIC.md.")
    return data


def _matrix(left, right, root):
    """Load only the trusted graph and tokenizer. Never resolve filenames from paragraphs."""
    try:
        import numpy as np
        import onnxruntime as ort
        import tokenizers
    except (OSError, ImportError):
        raise RuntimeError("Install the optional wheels in requirements-semantic.txt.") from None

    ort.disable_telemetry_events()
    tok = tokenizers.Tokenizer.from_str(_model_bytes(root, VOCAB).decode("utf-8"))
    tok.enable_truncation(max_length=TOKEN_LIMIT)
    tok.no_padding()
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 2
    opts.inter_op_num_threads = 1
    session = ort.InferenceSession(_model_bytes(root, GRAPH), sess_options=opts,
                                   providers=["CPUExecutionProvider"])
    # Single-row inference keeps dynamic activation quantization independent
    # of unrelated neighbours. Reuse exact duplicates within this call only.
    vectors = {}
    shortened = []
    for index, text in enumerate(left + right):
        if text not in vectors:
            encoded = tok.encode(text)
            inputs = {
                "input_ids": np.asarray([encoded.ids], dtype=np.int64),
                "attention_mask": np.asarray([encoded.attention_mask], dtype=np.int64),
                "token_type_ids": np.asarray([encoded.type_ids], dtype=np.int64),
            }
            states = session.run(["last_hidden_state"], inputs)[0][0]
            pooled = states[inputs["attention_mask"][0] != 0].mean(axis=0, dtype=np.float64)
            length = np.linalg.norm(pooled)
            if not np.isfinite(length) or length == 0:
                raise RuntimeError("The model returned an invalid vector.")
            vectors[text] = (pooled / length, bool(encoded.overflowing))
        if vectors[text][1]:
            shortened.append(index)
    a = np.stack([vectors[t][0] for t in left])
    b = np.stack([vectors[t][0] for t in right])
    versions = {"numpy": np.__version__, "onnxruntime": ort.__version__, "tokenizers": tokenizers.__version__}
    return (a @ b.T).tolist(), shortened, versions


def _rank(matrix):
    pairs = []
    for i, row in enumerate(matrix):
        if not all(math.isfinite(x) for x in row):
            raise RuntimeError("Invalid cosine similarity.")
        indices = sorted(range(len(row)), key=lambda j: (-row[j], j))[:TOP]
        for j in indices:
            pairs.append({"a": i, "b": j, "score": round(min(1.0, max(-1.0, row[j])), 7)})
    return pairs


def score(doc, model_dir):
    """Return the three nearest right-side candidates for each left paragraph."""
    if not isinstance(doc, dict) or doc.get("schema") != "paragraphs/1":
        raise ValueError("Expected a paragraphs/1 JSON object.")
    left, right = doc.get("left"), doc.get("right")
    lh, rh = _hashes(left), _hashes(right)
    try:
        matrix, shortened, versions = _matrix(left, right, model_dir)
    except RuntimeError:
        raise
    except Exception:
        # Library exceptions may echo an input or an absolute filesystem path.
        raise RuntimeError("Local inference failed. Check the pinned wheels and available memory.") from None
    split = len(left)
    return {
        "schema": "semantic-pairs/1",
        "model": MODEL,
        "revision": REVISION,
        "files": {name: digest for name, (_, digest) in PINS.items()},
        "runtime": versions,
        "method": "CPU uint8, masked mean, L2 normalization, cosine, top 3 right neighbours per left",
        "tokenLimit": TOKEN_LIMIT,
        "leftHashes": lh,
        "rightHashes": rh,
        "leftTruncated": [k for k in shortened if k < split],
        "rightTruncated": [k - split for k in shortened if k >= split],
        "pairs": _rank(matrix),
    }


def _unique(items):
    obj = dict(items)
    if len(obj) != len(items):
        raise ValueError("Duplicate keys in JSON.")
    return obj


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument("input", type=Path, help="paragraphs/1 JSON export")
    p.add_argument("--model-dir", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True, help="new output JSON path")
    args = p.parse_args(argv)
    try:
        with args.input.open("rb") as src:
            raw = src.read(MAX_INPUT + 1)
        if len(raw) > MAX_INPUT:
            raise ValueError("Input exceeds 16 MiB.")
        result = score(json.loads(raw.decode("utf-8-sig"), object_pairs_hook=_unique), args.model_dir)
        data = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        with args.out.open("x", encoding="utf-8", newline="\n") as out:
            out.write(data)
    except FileExistsError:
        p.error("Choose a new output path. Existing files are never overwritten.")
    except (OSError, RecursionError, UnicodeError, json.JSONDecodeError):
        p.error("Check the input JSON and local file permissions.")
    except (ValueError, RuntimeError) as exc:
        p.error(str(exc))
    n = len(result["leftTruncated"]) + len(result["rightTruncated"])
    print(f"Saved {len(result['pairs'])} candidates. Truncated paragraphs: {n}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
