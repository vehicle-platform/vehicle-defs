"""scripts/decisions_index.py: parsing, staleness check and numbering diagnostics."""

import importlib.util
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[3] / "scripts" / "decisions_index.py"
spec = importlib.util.spec_from_file_location("decisions_index", SCRIPT)
di = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = di
spec.loader.exec_module(di)

FIXTURE = """# ADR

## Decisions

**D-001 — Base choice** (2026-09-25, user)
Text.

~~**D-002 — Old choice**~~ (superseded by D-004) (2026-09-26, user)

**D-003 — PROVISIONAL (Claude) — Q-002: a guess** (2026-09-27, Claude)

**D-004 — New choice** _(amended by D-005)_ (2026-09-28, user)

**D-006 — After a gap** (2026-09-29, user)

## Open questions (awaiting decision)

| ID | Question | When | Note |
|---|---|---|---|
| Q-001 | ~~Done question~~ | **Resolved by D-004** | x |
| Q-002 | Still a question with a \\| pipe | later | x |
| Q-003 | ~~Old~~ resolved by D-004; still open: the rest | soon | x |
"""


@pytest.fixture
def source(tmp_path):
    path = tmp_path / "DECISIONS.md"
    path.write_text(FIXTURE, encoding="utf-8")
    return path


def test_parse_decisions(source):
    decisions = di.parse_decisions(source.read_text(encoding="utf-8").splitlines())
    by_num = {d.num: d for d in decisions}
    assert sorted(by_num) == [1, 2, 3, 4, 6]
    assert by_num[1].status == "active" and by_num[1].date == "2026-09-25"
    assert by_num[2].status == "superseded"
    assert by_num[3].status == "provisional"
    assert by_num[3].title == "Q-002: a guess"
    assert by_num[4].status == "amended"
    assert by_num[1].line == 5


def test_parse_questions(source):
    questions = di.parse_questions(source.read_text(encoding="utf-8").splitlines())
    open_ids = [q.num for q in questions if not q.resolved]
    assert open_ids == [2, 3]


def test_render_sections_and_counts(source):
    text, dups, gaps = di.build(source)
    assert text.index("## Provisional") < text.index("## Open questions")
    assert text.index("## Open questions") < text.index("## All decisions")
    assert "5 decisions, 1 provisional, 1 superseded, 2 open questions" in text
    assert "Highest D-006, highest Q-003" in text
    assert dups == []
    assert gaps == ["missing D-005"]


def test_duplicates_detected(tmp_path):
    path = tmp_path / "DECISIONS.md"
    path.write_text(FIXTURE + "\n**D-001 — Again** (2026-10-01, user)\n", encoding="utf-8")
    _, dups, _ = di.build(path)
    assert dups == ["duplicate D-001"]


def test_check_detects_stale_index(source, tmp_path, monkeypatch):
    index = tmp_path / "DECISIONS-INDEX.md"
    monkeypatch.setattr(di, "SOURCE", source)
    monkeypatch.setattr(di, "INDEX", index)
    assert di.main(["--check"]) == 1  # missing index is stale
    assert di.main([]) == 0
    assert di.main(["--check"]) == 0
    source.write_text(FIXTURE + "\n**D-007 — Later** (2026-10-02, user)\n", encoding="utf-8")
    assert di.main(["--check"]) == 1


def test_real_index_is_current():
    text, dups, _ = di.build()
    assert dups == []
    assert di.INDEX.read_text(encoding="utf-8") == text
