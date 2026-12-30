"""Report line and branch coverage separately and enforce package line minima."""

import argparse
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("packages", nargs="+", metavar="PATH[=MINIMUM_PERCENT]")
    arguments = parser.parse_args()

    report = json.loads(arguments.report.read_text(encoding="utf-8"))
    if not report["meta"]["branch_coverage"]:
        parser.error("the coverage report must include branch measurements")

    passed = True
    for package in arguments.packages:
        path, _, minimum = package.partition("=")
        summaries = [
            file["summary"]
            for name, file in report["files"].items()
            if Path(name).is_relative_to(path)
        ]
        if not summaries:
            print(f"::error::{path}: missing coverage data")
            passed = False
            continue

        statements = sum(summary["num_statements"] for summary in summaries)
        if not statements:
            print(f"::notice::{path}: no tests yet (no executable lines)")
            continue

        covered = sum(summary["covered_lines"] for summary in summaries)
        branches = sum(summary["num_branches"] for summary in summaries)
        covered_branches = sum(summary["covered_branches"] for summary in summaries)
        print(
            f"{path}: {covered / statements:.2%} line coverage "
            f"({covered}/{statements}), {covered_branches}/{branches} branches covered"
        )
        if minimum and covered * 100 < int(minimum) * statements:
            print(f"::error::{path}: line coverage is below {minimum}%")
            passed = False

    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
