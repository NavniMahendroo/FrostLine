"""Opens GitHub issues from ISSUES.md using the GitHub CLI (`gh`). For maintainers.

    python scripts/seed_issues.py --dry-run                 # show what would be created
    python scripts/seed_issues.py --only E01,E02,M03        # create a wave of specific issues
    python scripts/seed_issues.py --level easy --label SWoC27

Labels are created if missing. Issues whose title already exists (open or closed) are skipped,
so the script is safe to run again.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HEADING = re.compile(r"^### ([EMH]\d{2}): (.+)$")
META = re.compile(r"^Level: (\w+) \| Area: ([^|]+?)(?: \| Files: (.+))?$")

LABELS = {
    "good first issue": ("7057ff", "Good for newcomers"),
    "level: easy": ("c2e0c6", "Easy: one area, a first contribution"),
    "level: medium": ("fbca04", "Medium: a feature or fix across a few files"),
    "level: hard": ("d93f0b", "Hard: engine, protocol or infrastructure"),
    "repeatable": ("bfdadc", "Many people can each do one"),
}


@dataclass
class Issue:
    code: str
    title: str
    level: str
    areas: list[str]
    body: str

    @property
    def labels(self) -> list[str]:
        labels = [f"level: {self.level}", *(f"area: {a}" for a in self.areas)]
        if self.level == "easy":
            labels.append("good first issue")
        if "(repeatable)" in self.title:
            labels.append("repeatable")
        return labels


def parse(text: str) -> list[Issue]:
    issues: list[Issue] = []
    current: Issue | None = None
    for line in text.splitlines():
        if line.startswith("## "):
            current = None
        if match := HEADING.match(line):
            current = Issue(match[1], match[2].strip(), "", [], "")
            issues.append(current)
            continue
        if current is None:
            continue
        if (meta := META.match(line)) and not current.level:
            current.level = meta[1].lower()
            current.areas = [a.strip() for a in meta[2].split(",")]
        current.body += line + "\n"
    for issue in issues:
        issue.body = issue.body.strip() + f"\n\n---\nCatalogue id: {issue.code}"
    return issues


def gh(*args: str) -> str:
    return subprocess.run(["gh", *args], check=True, capture_output=True, text=True).stdout


def ensure_labels(names: set[str]) -> None:
    for name in sorted(names):
        colour, description = LABELS.get(name, ("bfd4f2", "Where the change lives"))
        gh("label", "create", name, "--color", colour, "--description", description, "--force")


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--only", help="comma-separated catalogue codes, e.g. E01,M03")
    parser.add_argument("--level", choices=("easy", "medium", "hard"))
    parser.add_argument("--label", action="append", default=[], help="extra label, e.g. a program label")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--file", default=str(ROOT / "ISSUES.md"), help="path to the issue catalogue")
    args = parser.parse_args()

    issues = parse(Path(args.file).read_text(encoding="utf-8"))
    if args.only:
        wanted = {code.strip().upper() for code in args.only.split(",")}
        issues = [i for i in issues if i.code in wanted]
    if args.level:
        issues = [i for i in issues if i.level == args.level]

    if args.dry_run:
        for issue in issues:
            print(f"{issue.code}  {issue.title}  [{', '.join(issue.labels + args.label)}]")
        print(f"\n{len(issues)} issue(s) would be created.")
        return 0

    existing = {
        i["title"]
        for i in json.loads(gh("issue", "list", "--state", "all", "--limit", "500", "--json", "title"))
    }
    ensure_labels({label for issue in issues for label in issue.labels} | set(args.label))
    for issue in issues:
        if issue.title in existing:
            print(f"skip    {issue.code} (already exists)")
            continue
        labels = ",".join(issue.labels + args.label)
        url = gh("issue", "create", "--title", issue.title, "--body", issue.body, "--label", labels).strip()
        print(f"created {issue.code} {url}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
