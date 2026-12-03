# /// script
# requires-python = ">=3.13"
# dependencies = ["httpx>=0.28", "pytest>=8"]
# ///
"""Tests for shipping.py. Run: uv run scripts/test_shipping.py"""

import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
from shipping import END, START, Item, render, replace_section


def item(day: int, repo: str, title: str, kind: str = "pr") -> Item:
    return Item(
        date(2026, 12, day), kind, repo, title, f"https://github.com/x/{repo}/pull/1"
    )


def test_newest_first_and_releases_before_prs_on_the_same_day():
    out = render(
        [
            item(2, "a", "Old fix"),
            item(3, "b", "New fix"),
            item(3, "c", "v1.0.0", kind="release"),
        ]
    ).splitlines()
    assert "Released [v1.0.0]" in out[0]
    assert "New fix" in out[1]
    assert "Old fix" in out[2]


def test_the_same_change_in_several_repos_is_one_line():
    out = render([item(3, r, "Draw the diagrams") for r in ["a", "b"]])
    assert out.count("\n") == 0
    assert (
        "[a](https://github.com/mprathirao-stack/a), [b](https://github.com/mprathirao-stack/b)"
        in out
    )


def test_many_repos_are_counted_not_listed():
    out = render([item(3, r, "Same fix") for r in "abcdefg"])
    assert "in 7 repos" in out


def test_limit_and_empty():
    assert (
        len(
            render(
                [item(d, "a", f"Fix {d}") for d in range(1, 20)], limit=6
            ).splitlines()
        )
        == 6
    )
    assert render([]) == "_Nothing shipped yet._"


def test_only_the_text_between_markers_changes():
    text = f"intro\n{START}\nold\n{END}\noutro\n"
    assert replace_section(text, "new") == f"intro\n{START}\nnew\n{END}\noutro\n"


def test_missing_markers_fail_loudly():
    with pytest.raises(SystemExit):
        replace_section("no markers here", "new")


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
