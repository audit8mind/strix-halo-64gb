"""Read an already scoped Gufo startup log from stdin. Emit only capacity counters."""
import json
import re
import sys

KEYS = ("sessions", "context", "full_context_sessions", "shared_state_bytes")


def parse(lines):
    matches = []
    for line in lines:
        if not re.search(r"(?<!\w)event=sessions_share_state(?=\s|$)", line):
            continue
        row = {}
        for key in KEYS:
            values = re.findall(r"(?<!\w)" + key + r"=(\d+)(?=\s|$)", line)
            if len(values) != 1 or int(values[0]) <= 0:
                raise ValueError(f"Expected one positive {key} value per event.")
            row[key] = int(values[0])
        matches.append(row)
    if len(matches) != 1:
        raise ValueError(f"Expected one shared-state event in a single startup, found {len(matches)}.")
    return matches[0]


def main():
    try:
        row = parse(sys.stdin)
    except ValueError as exc:
        sys.exit(f"INCONCLUSIVE: {exc}")
    print(json.dumps(row))
    if (row["sessions"], row["context"], row["full_context_sessions"]) != (4, 262144, 3):
        sys.exit("DIFFERENT: the capacity tuple differs from the historical observation.")


if __name__ == "__main__":
    main()
