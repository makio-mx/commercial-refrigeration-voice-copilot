"""Deterministic mocked tools. Safe to re-run; work-order writes stay in demo JSON."""

from tools.store import load_work_orders


def main() -> None:
    records = load_work_orders()
    print(f"Demo work orders ready: {', '.join(records)}")


if __name__ == "__main__":
    main()
