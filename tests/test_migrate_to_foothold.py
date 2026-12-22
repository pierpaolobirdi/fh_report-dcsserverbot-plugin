"""migrate_to_foothold.py: from fh_report to the Foothold plugin of DCSServerBot."""
import importlib.util
import json
from importlib.machinery import SourceFileLoader
from pathlib import Path

import pytest

import migrate_to_foothold as m

ROOT = Path(__file__).resolve().parents[1]

SCHEMA = """schema;instance_schema:
  type: map
schema;element_schema:
  type: map
  mapping:
    channel_id: {type: any}
    campaign_name: {type: str}
"""


def _bot(tmp_path, foothold=True):
    bot = tmp_path / "bot"
    (bot / "config" / "plugins").mkdir(parents=True)
    (bot / "plugins" / "fh_report").mkdir(parents=True)
    (bot / "config" / "main.yaml").write_bytes(b"opt_plugins:\r\n  - cloud   # keep\r\n  - fh_report\r\nx: 1\r\n")
    (bot / "config" / "plugins" / "fh_report.yaml").write_bytes(
        b'DEFAULT:\r\n  show_new_release: true\r\n  player_cmd_hint_text: "Type /fh_report player"\r\n'
        b"DCS.a:\r\n  channel_id: 1\r\n  campaign_name: A\r\n")
    (bot / "plugins" / "fh_report" / "message_ids.json").write_text(json.dumps({"DCS.a": 5}))
    if foothold:
        (bot / "plugins" / "foothold" / "schemas").mkdir(parents=True)
        (bot / "plugins" / "foothold" / "report.py").write_text("")
        (bot / "plugins" / "foothold" / "schemas" / "foothold_schema.yaml").write_text(SCHEMA)
    return bot


def test_full_migration_keeps_backups_and_line_endings(tmp_path):
    bot = _bot(tmp_path)
    before = (bot / "config" / "main.yaml").read_bytes()
    assert m.migrate(bot, ask=lambda _: "y") == 0
    new = (bot / "config" / "plugins" / "foothold.yaml").read_bytes()
    assert b"show_new_release" not in new and b"/foothold player" in new and b"\r\n" in new
    assert (bot / "config" / "main.yaml").read_bytes() == before.replace(b"- fh_report", b"- foothold")
    assert json.loads((bot / "config" / "plugins" / "foothold" / "message_ids.json").read_text()) == {"DCS.a": 5}
    backup = next((bot / "config").glob("backup_foothold_*"))
    assert (backup / "main.yaml").read_bytes() == before
    assert m.migrate(bot, ask=lambda _: "y") == 0      # running it twice changes nothing
    assert len(list((bot / "config").glob("backup_foothold_*"))) == 1


def test_nothing_changes_without_the_foothold_plugin_or_a_yes(tmp_path):
    for bot, answer in ((_bot(tmp_path / "1", foothold=False), "y"), (_bot(tmp_path / "2"), "n")):
        before = {p: p.read_bytes() for p in bot.rglob("*") if p.is_file()}
        assert m.migrate(bot, ask=lambda _: answer) == 1
        assert {p: p.read_bytes() for p in bot.rglob("*") if p.is_file()} == before


def test_main_yaml_forms():
    assert m.convert_main("opt_plugins: [cloud, fh_report]\n") == ("opt_plugins: [cloud, foothold]\n", True)
    assert m.convert_main("opt_plugins:\n- foothold\n- fh_report\n") == ("opt_plugins:\n- foothold\n", True)
    assert m.convert_main("other:\n- fh_report\n") == ("other:\n- fh_report\n", False)


def test_the_shipped_configuration_has_no_unknown_option():
    text = m.convert_config((ROOT / "config" / "plugins" / "fh_report.yaml").read_text(encoding="utf-8"))
    schema = (ROOT / "plugins" / "fh_report" / "schemas" / "fh_report_schema.yaml").read_text(encoding="utf-8")
    assert m.unknown_options(text, schema) == []
    assert "show_new_release" not in text and "show_unranked_pilots - Also" in text
    assert text.startswith("# foothold.yaml")
    assert m.unknown_options("DCS.a:\n  channel_id: 1\n  nonsense: 2\n", SCHEMA) == ["nonsense"]


def _gui():
    pytest.importorskip("tkinter")
    loader = SourceFileLoader("migrate_gui", str(ROOT / "migrate_to_foothold_gui.pyw"))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader("migrate_gui", loader))
    loader.exec_module(module)
    return module


def test_window_asks_with_the_plan_and_reports_the_result(tmp_path):
    bot, asked, shown = _bot(tmp_path), [], []
    assert _gui().run(str(bot), lambda plan: asked.append(plan) or True, lambda t, ok: shown.append((t, ok))) == 0
    assert "create foothold.yaml" in asked[0] and str(bot) in asked[0]
    assert shown[0][1] and shown[0][0].startswith("Done.")


def test_window_reports_a_folder_that_is_not_a_bot(tmp_path):
    shown = []
    assert _gui().run(str(tmp_path), lambda plan: True, lambda t, ok: shown.append((t, ok))) == 1
    assert not shown[0][1] and "main.yaml not found" in shown[0][0]
