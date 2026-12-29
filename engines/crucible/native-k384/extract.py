"""Recover the ordered expert IDs from the pinned GGUF and native gates. Python 3.12+."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct

PAYLOAD = "b175fd85f7451f5e9add4ee3241612ad7aa4ac24acf7f5b6464fc757ca88ba15"
FILE = "0e8507ba24c2ad8f272222176360d36367558c23f9b1cfbc536b473c65d270df"


def require(ok, what):
    if not ok:
        raise ValueError(what)


def verify(path, expected):
    with path.open("rb") as f:
        require(hashlib.file_digest(f, "sha256").hexdigest() == expected, path.name)


def gguf_offsets(f):
    """Subset of little-endian GGUF v3 needed for this exact input."""
    def number(fmt):
        return struct.unpack("<" + fmt, f.read(struct.calcsize("<" + fmt)))[0]

    def string():
        return f.read(number("Q")).decode()

    def skip(kind, n=1):
        sizes = {0: 1, 1: 1, 2: 2, 3: 2, 4: 4, 5: 4, 6: 4, 7: 1, 10: 8, 11: 8, 12: 8}
        if kind == 8:
            for _ in range(n):
                f.seek(number("Q"), 1)
        elif kind == 9:
            for _ in range(n):
                skip(number("I"), number("Q"))
        else:
            f.seek(sizes[kind] * n, 1)

    require(f.read(4) == b"GGUF" and number("I") == 3, "expected GGUF v3")
    count, fields = number("Q"), number("Q")
    alignment = 32
    for _ in range(fields):
        key, kind = string(), number("I")
        if key == "general.alignment":
            require(kind == 4, "invalid alignment")
            alignment = number("I")
        else:
            skip(kind)
    tensors = {}
    for _ in range(count):
        name = string()
        shape = tuple(number("Q") for _ in range(number("I")))
        tensors[name] = shape, number("I"), number("Q")
    start = (f.tell() + alignment - 1) // alignment * alignment
    return start, tensors


def read_native(root, index, headers, name, dtype, shape):
    shard = root / index[name]
    with shard.open("rb") as f:
        if shard not in headers:
            length, = struct.unpack("<Q", f.read(8))
            headers[shard] = (8 + length, json.loads(f.read(length)))
        start, header = headers[shard]
        tensor = header[name]
        require(tensor["dtype"] == dtype and tensor["shape"] == shape, name)
        lo, hi = tensor["data_offsets"]
        f.seek(start + lo)
        data = f.read(hi - lo)
        require(len(data) == hi - lo, name)
        return data


def match(native, bias, gates, scores):
    width = 3072 * 4
    require(len(native) == 512 * width // 2 and len(bias) == 512 * 4, "native dimensions")
    # BF16 occupies the high half of each little-endian F32 word.
    full = bytearray(512 * width)
    full[2::4], full[3::4] = native[::2], native[1::2]
    ids = {bytes(full[i*width:(i+1)*width]): i for i in range(512)}
    require(len(ids) == 512, "ambiguous gate")
    keep = [ids[gates[i*width:(i+1)*width]] for i in range(384)]
    require(keep == sorted(set(keep)), "duplicate or unordered router rows")
    require(b"".join(bias[4*i:4*i+4] for i in keep) == scores, "bias mismatch")
    return keep


def recover(root, diet):
    index = json.loads((root / "consolidated.safetensors.index.json").read_bytes())["weight_map"]
    layers = sorted(int(m[1]) for k in index if (m := re.fullmatch(r"layers\.(\d+)\.gate\.weight", k)))
    headers, mapping = {}, {}
    with diet.open("rb") as f:
        start, tensors = gguf_offsets(f)

        def floats(name, dims, size):
            shape, kind, offset = tensors[name]
            require(kind == 0 and shape == dims, name)
            f.seek(start + offset)
            data = f.read(size)
            require(len(data) == size, name)
            return data

        blocks = sorted(int(m[1]) for k in tensors if (m := re.fullmatch(r"blk\.(\d+)\.ffn_gate_inp\.weight", k)))
        require(len(layers) == len(blocks) == 28, "layer count")
        for block, layer in zip(blocks, layers):
            mapping[str(block)] = match(
                read_native(root, index, headers, f"layers.{layer}.gate.weight", "BF16", [512, 3072]),
                read_native(root, index, headers, f"layers.{layer}.router_biases", "F32", [512]),
                floats(f"blk.{block}.ffn_gate_inp.weight", (3072, 384), 384 * 3072 * 4),
                floats(f"blk.{block}.exp_probs_b.bias", (384,), 384 * 4))
    return mapping


def encode(mapping):
    def compact(obj):
        return json.dumps(obj, separators=(",", ":")).encode("ascii")
    digest = hashlib.sha256(compact(mapping)).hexdigest()
    require(digest == PAYLOAD, "unexpected expert selection")
    data = compact(dict(meta=dict(payload_sha256=digest), mapping=mapping)) + b"\n"
    require(len(data) == 40972 and hashlib.sha256(data).hexdigest() == FILE, "map encoding")
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("diet", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    pins = json.loads((Path(__file__).resolve().parents[3] / "sources.json").read_bytes())["nano_20261228_29"]
    verify(args.diet, pins["diet_vulkan"]["files_sha256"]["NemoChonk-Diet-95B-A7B-K384.gguf"])
    for name, digest in pins["crucible"]["files_sha256"].items():
        verify(args.checkpoint / name, digest)
    data = encode(recover(args.checkpoint, args.diet))
    with args.output.open("xb") as f:
        f.write(data)
    print(FILE, args.output)


if __name__ == "__main__":
    main()
