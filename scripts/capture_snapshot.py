import argparse
from pathlib import Path
from src.data.ctgov_client import DEFAULT_CONDITIONS, capture

def main() -> None:
    parser = argparse.ArgumentParser(description="Freeze a field restricted public registry snapshot")
    parser.add_argument("--condition", action="append")
    parser.add_argument("--per-condition", type=int, default=8)
    parser.add_argument("--include-id", action="append", default=[])
    parser.add_argument("--out", type=Path, default=Path("data/snapshots"))
    args = parser.parse_args()
    if args.per_condition < 1:
        parser.error("--per-condition must be positive")
    snapshot = capture(args.out, args.condition or list(DEFAULT_CONDITIONS),
                       args.per_condition, tuple(args.include_id))
    print(snapshot["snapshot_id"], {key: len(rows) for key, rows in snapshot["groups"].items()})

if __name__ == "__main__":
    main()
