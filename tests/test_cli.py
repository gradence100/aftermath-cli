"""Tests for aftermath CLI."""

import json
import os
import sys
import tempfile
from pathlib import Path

# Add parent to path so we can import the package
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from aftermath.cli import (
    _ensure_dirs,
    _next_id,
    _record_path,
    _load_tags,
    _save_tags,
    _update_tags,
    cmd_new,
    cmd_list,
    cmd_show,
    cmd_tags,
)


class Args:
    """Simple args mock."""
    def __init__(self, **kw):
        for k, v in kw.items():
            setattr(self, k, v)


def test_ensure_dirs_creates_path():
    with tempfile.TemporaryDirectory() as tmp:
        rp = _ensure_dirs(tmp)
        assert rp.exists()
        assert rp.name == "records"


def test_next_id_starts_at_001():
    with tempfile.TemporaryDirectory() as tmp:
        rp = Path(tmp) / "records"
        rp.mkdir()
        assert _next_id(rp) == "001"


def test_next_id_increments():
    with tempfile.TemporaryDirectory() as tmp:
        rp = Path(tmp) / "records"
        rp.mkdir()
        (rp / "001.md").write_text("test")
        (rp / "002.md").write_text("test")
        assert _next_id(rp) == "003"


def test_next_id_skips_non_digit():
    with tempfile.TemporaryDirectory() as tmp:
        rp = Path(tmp) / "records"
        rp.mkdir()
        (rp / "001.md").write_text("test")
        (rp / "notes.md").write_text("test")
        assert _next_id(rp) == "002"


def test_record_path_format():
    p = _record_path("/tmp/store", "005")
    assert str(p) == "/tmp/store/records/005.md"


def test_tags_roundtrip():
    with tempfile.TemporaryDirectory() as tmp:
        _save_tags(tmp, {"db": ["001", "002"]})
        loaded = _load_tags(tmp)
        assert loaded == {"db": ["001", "002"]}


def test_update_tags_adds_new():
    with tempfile.TemporaryDirectory() as tmp:
        _update_tags(tmp, "003", ["network", "timeout"])
        tags = _load_tags(tmp)
        assert "network" in tags
        assert "timeout" in tags
        assert "003" in tags["network"]


def test_update_tags_appends_to_existing():
    with tempfile.TemporaryDirectory() as tmp:
        _save_tags(tmp, {"network": ["001"]})
        _update_tags(tmp, "002", ["network"])
        tags = _load_tags(tmp)
        assert "002" in tags["network"]
        assert "001" in tags["network"]


def test_update_tags_dedup():
    with tempfile.TemporaryDirectory() as tmp:
        _update_tags(tmp, "001", ["db"])
        _update_tags(tmp, "001", ["db"])
        tags = _load_tags(tmp)
        assert tags["db"] == ["001"]


def test_cmd_new_creates_record():
    with tempfile.TemporaryDirectory() as tmp:
        args = Args(
            dir=tmp,
            title="DB outage",
            severity="critical",
            summary="Database went down",
            cause="Connection pool exhausted",
            action="Restarted cluster",
            prevent="Add connection pooling limits",
            tags="database,infrastructure",
        )
        ret = cmd_new(args)
        assert ret == 0
        records_dir = Path(tmp) / "records"
        assert (records_dir / "001.md").exists()
        content = (records_dir / "001.md").read_text()
        assert "DB outage" in content
        assert "Connection pool exhausted" in content


def test_cmd_new_without_tags():
    with tempfile.TemporaryDirectory() as tmp:
        args = Args(
            dir=tmp,
            title="Test",
            severity="low",
            summary="Test incident",
            cause="unknown",
            action="",
            prevent="",
            tags="",
        )
        ret = cmd_new(args)
        assert ret == 0


def test_cmd_list_empty():
    with tempfile.TemporaryDirectory() as tmp:
        args = Args(dir=tmp, tag=None)
        ret = cmd_list(args)
        assert ret == 0


def test_cmd_list_with_records(capsys):
    with tempfile.TemporaryDirectory() as tmp:
        args1 = Args(dir=tmp, title="First", severity="high", summary="x", cause="y", action="z", prevent="w", tags="net")
        cmd_new(args1)
        args2 = Args(dir=tmp, title="Second", severity="low", summary="x", cause="y", action="z", prevent="w", tags="")
        cmd_new(args2)
        
        args_list = Args(dir=tmp, tag=None)
        cmd_list(args_list)
        captured = capsys.readouterr()
        assert "001" in captured.out
        assert "002" in captured.out
        assert "2 total records" in captured.out


def test_cmd_show_existing():
    with tempfile.TemporaryDirectory() as tmp:
        args = Args(dir=tmp, title="ShowTest", severity="medium", summary="Show me", cause="cause", action="action", prevent="prevent", tags="test")
        cmd_new(args)
        args_show = Args(dir=tmp, id="001")
        ret = cmd_show(args_show)
        assert ret == 0


def test_cmd_show_missing():
    with tempfile.TemporaryDirectory() as tmp:
        args = Args(dir=tmp, id="999")
        ret = cmd_show(args)
        assert ret == 1


def test_cmd_tags_with_data(capsys):
    with tempfile.TemporaryDirectory() as tmp:
        args1 = Args(dir=tmp, title="A", severity="low", summary="x", cause="y", action="z", prevent="w", tags="database,network")
        cmd_new(args1)
        args2 = Args(dir=tmp, title="B", severity="low", summary="x", cause="y", action="z", prevent="w", tags="database")
        cmd_new(args2)
        
        args_tags = Args(dir=tmp)
        cmd_tags(args_tags)
        captured = capsys.readouterr()
        assert "database" in captured.out
        assert "network" in captured.out


def test_cmd_tags_empty():
    with tempfile.TemporaryDirectory() as tmp:
        args = Args(dir=tmp)
        ret = cmd_tags(args)
        assert ret == 0
