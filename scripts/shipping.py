# /// script
# requires-python = ">=3.13"
# dependencies = ["httpx>=0.28"]
# ///
"""Rewrite the "What I'm shipping" part of README.md from my public repos' releases and merged PRs.

Run by .github/workflows/shipping.yml once a day; locally: GH_TOKEN=$(gh auth token) uv run scripts/shipping.py
Only the text between the two markers in README.md changes. The same change merged in several repos
on the same day (say, one README fix everywhere) is shown once, with the repos listed.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import httpx

OWNER = "mprathirao-stack"
README = Path(__file__).resolve().parent.parent / "README.md"
START, END = "<!-- shipping:start -->", "<!-- shipping:end -->"
SHOW = 6  # lines in the list


@dataclass(frozen=True)
class Item:
    day: date
    kind: str  # "release" or "pr"
    repo: str
    title: str
    url: str


def fetch(client: httpx.Client) -> list[Item]:
    """Releases and merged pull requests from every public, non-fork repo except this profile."""
    repos = client.get(
        f"/users/{OWNER}/repos", params={"type": "owner", "per_page": 100}
    ).json()
    items: list[Item] = []
    for repo in repos:
        name = repo["name"]
        if repo["fork"] or repo["archived"] or repo["private"] or name == OWNER:
            continue
        for rel in client.get(
            f"/repos/{OWNER}/{name}/releases", params={"per_page": 5}
        ).json():
            if rel["draft"] or not rel["published_at"]:
                continue
            title = rel["name"] or rel["tag_name"]
            items.append(
                Item(
                    date.fromisoformat(rel["published_at"][:10]),
                    "release",
                    name,
                    title,
                    rel["html_url"],
                )
            )
        pulls = client.get(
            f"/repos/{OWNER}/{name}/pulls",
            params={
                "state": "closed",
                "sort": "updated",
                "direction": "desc",
                "per_page": 20,
            },
        ).json()
        for pr in pulls:
            if pr["merged_at"]:
                items.append(
                    Item(
                        date.fromisoformat(pr["merged_at"][:10]),
                        "pr",
                        name,
                        pr["title"],
                        pr["html_url"],
                    )
                )
    return items


def render(items: list[Item], limit: int = SHOW) -> str:
    """Newest first, one line per change; the same title on the same day across repos becomes one line."""
    groups: dict[tuple[date, str, str], list[Item]] = {}
    for item in items:
        groups.setdefault((item.day, item.kind, item.title), []).append(item)
    rows = sorted(
        groups.values(), key=lambda g: (g[0].day, g[0].kind == "release"), reverse=True
    )[:limit]
    if not rows:
        return "_Nothing shipped yet._"
    lines = []
    for group in rows:
        first = group[0]
        when = f"{first.day:%b} {first.day.day}"
        verb = "🚀 Released" if first.kind == "release" else "✅ Merged"
        where = ", ".join(
            f"[{i.repo}](https://github.com/{OWNER}/{i.repo})"
            for i in sorted(group, key=lambda i: i.repo)
        )
        if len(group) > 3:
            where = f"{len(group)} repos"
        lines.append(f"- **{when}** · {verb} [{first.title}]({first.url}) in {where}")
    return "\n".join(lines)


def replace_section(text: str, block: str) -> str:
    """Put `block` between the markers. Fails loudly if they're missing, rather than touching anything else."""
    pattern = re.compile(re.escape(START) + r".*?" + re.escape(END), re.DOTALL)
    if not pattern.search(text):
        raise SystemExit(f"README.md has no {START} … {END} markers")
    return pattern.sub(lambda _: f"{START}\n{block}\n{END}", text, count=1)


def main() -> None:
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    headers = {
        "Accept": "application/vnd.github+json",
        **({"Authorization": f"Bearer {token}"} if token else {}),
    }
    with httpx.Client(
        base_url="https://api.github.com", headers=headers, timeout=30
    ) as client:
        block = render(fetch(client))
    old = README.read_text()
    new = replace_section(old, block)
    if new != old:
        README.write_text(new)
    print("updated" if new != old else "no change")


if __name__ == "__main__":
    main()
