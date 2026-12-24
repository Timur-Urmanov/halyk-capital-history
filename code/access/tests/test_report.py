"""Отчёт об ошибке загрузчика совпадает с записанными данными и не расходится с самим загрузчиком."""
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import fetch  # noqa: E402
import importlib.util  # noqa: E402

_spec = importlib.util.spec_from_file_location("access_build", HERE / "build.py")
report = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(report)
load = report.load


def test_report_is_generated_from_the_recorded_data(tmp_path, monkeypatch):
    saved = report.OUT.read_text(encoding="utf-8")
    monkeypatch.setattr(report, "ROOT", tmp_path)
    monkeypatch.setattr(report, "OUT", tmp_path / "ACCESS_DEFECT.md")
    report.main()
    assert saved == report.OUT.read_text(encoding="utf-8")


def test_every_site_closed_by_mistake_is_open_for_the_loader_now():
    """Сайт из списка ошибок не может оставаться закрытым из-за правила для обучающего робота."""
    for s in load("sites")["sites"]:
        assert s["class"] in {k for k, *_ in report.CLASSES} and s["site"], s
        if s["class"] == "our_error_training":
            for name in ("ClaudeBot", "anthropic-ai", "GPTBot"):
                assert fetch.decide(s["site"], "/", 200, f"User-agent: {name}\nDisallow: /\n")["ok"], (s["site"], name)


def test_rule_history_keeps_both_mistakes_and_corrections():
    h = load("history")["versions"]
    assert all(v["when"] and v["step"] and v["rule"] and v["kind"] and v["fixed"] for v in h)
    assert {"дефект", "отступление", "слишком широкое правило", "исправление"} <= {v["kind"] for v in h}
    assert min(v["step"] for v in h if v["kind"] == "дефект") == 96


def test_repeats_and_effects_point_to_existing_records():
    claims = {c["id"] for c in json.loads((ROOT / "data/history/historical_claims.json").read_text(encoding="utf-8"))}
    eff = load("effects")
    for f in eff["facts"]:
        assert f["claim"] in claims and f["cause"] in report.CAUSES and f["what"], f
    assert {c["claim"] for c in eff["corrections"]} <= claims
    for r in load("retries")["rows"]:
        assert r["site"] and r["result"] in ("новое", "подтвердило", "опровергло", "ничего", "отказ сайта", "закрыто владельцем", "адрес не открылся"), r
    assert set(load("dependence")["claims"]) <= claims


def test_report_has_no_internal_keys_and_names_no_real_violation_as_harmless():
    t = report.OUT.read_text(encoding="utf-8")
    assert not re.search(r"\bS1\d\d[A-Z0-9]*_|\bG_[A-Z]\b|/tmp/|scratchpad", t)
    assert "sec.gov" in t and "gtreview.com" in t   # настоящие отступления названы
