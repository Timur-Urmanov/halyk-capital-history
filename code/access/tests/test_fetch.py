"""Регрессия загрузчика: дефект шагов 96–117, когда правило обучающего робота принимали за общий запрет."""
import pathlib
import re
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "code" / "access"))
import fetch as F  # noqa: E402

TRAINING = "User-agent: *\nContent-Signal: search=yes,ai-train=no,use=reference\nAllow: /\n\n" + "".join(
    f"User-agent: {n}\nDisallow: /\n\n" for n in ("Amazonbot", "ClaudeBot", "anthropic-ai", "Claude-Web", "GPTBot", "CCBot"))


def test_training_robot_rule_is_not_a_general_ban():
    assert F.decide("www.themoscowtimes.com", "/1994/07/08/page", 200, TRAINING)["ok"]


@pytest.mark.parametrize("name", ["ClaudeBot", "anthropic-ai", "claude-web", "GPTBot", "CCBot", "Google-Extended"])
def test_each_training_name_alone_does_not_close_the_site(name):
    assert F.decide("example.kz", "/a", 200, f"User-agent: {name}\nDisallow: /\n")["ok"]


def test_general_ban_is_respected_and_quoted():
    d = F.decide("example.kz", "/a", 200, "User-agent: *\nDisallow: /\n")
    assert not d["ok"] and d["cls"] == "owner_robots" and d["rule"] == "User-agent: *; Disallow: /"


def test_ban_on_reading_at_user_request_is_a_separate_class():
    d = F.decide("example.kz", "/a", 200, "User-agent: *\nAllow: /\nUser-agent: Claude-User\nDisallow: /\n")
    assert not d["ok"] and d["cls"] == "owner_assistant"
    # сайт закрыл обучение, но разрешил чтение по просьбе пользователя
    text = "User-agent: ClaudeBot\nDisallow: /\n\nUser-agent: Claude-User\nDisallow: /account\n"
    assert F.decide("ftm.eu", "/article", 200, text)["ok"] and not F.decide("ftm.eu", "/account", 200, text)["ok"]


def test_own_name_wins_over_star():
    text = f"User-agent: *\nDisallow: /\nUser-agent: {F.NAME}\nAllow: /\n"
    assert F.decide("example.kz", "/a", 200, text)["ok"]
    assert not F.decide("example.kz", "/a", 200, f"User-agent: {F.NAME}\nDisallow: /\n")["ok"]


def test_owner_signal_against_ai_input_is_respected():
    d = F.decide("example.kz", "/a", 200, "User-agent: *\nContent-Signal: ai-train=no, ai-input=no\nAllow: /\n")
    assert not d["ok"] and d["cls"] == "owner_signal"
    assert F.decide("nur.kz", "/a", 200, "User-agent: *\nContent-Signal: ai-train=no, search=yes, ai-input=yes\nAllow: /\n")["ok"]


def test_missing_robots_means_no_rules_and_silence_is_technical():
    for code in (400, 401, 403, 404, 410):
        assert F.decide("example.kz", "/a", code)["ok"]
    for code in ("000", 500, 502, 503):
        assert F.decide("example.kz", "/a", code)["cls"] == "technical"
    assert F.decide("example.kz", "/a", 429)["cls"] == "owner_refusal"
    assert F.decide("example.kz", "/a", 200, "<html>нет такой страницы</html>")["ok"]


def test_only_the_named_part_of_a_site_is_closed():
    sec = "User-agent: *\nAllow: /Archives/edgar/data\nDisallow: /cgi-bin\nDisallow: /Archives/bin\n"
    assert not F.decide("www.sec.gov", "/cgi-bin/browse-edgar?action=getcompany", 200, sec)["ok"]
    assert F.decide("www.sec.gov", "/Archives/edgar/data/19252/", 200, sec)["ok"]
    assert F.decide("www.sec.gov", "/Archives/edgar/full-index/1997/QTR2/", 200, sec)["ok"]
    bailii = "User-agent: *\nDisallow: /ew\nDisallow: /uk\n"
    assert F.decide("www.bailii.org", "/", 200, bailii)["ok"] and not F.decide("www.bailii.org", "/ew/cases/x", 200, bailii)["ok"]


def test_longest_rule_wins_and_allow_wins_a_tie():
    text = "User-agent: *\nDisallow: /a\nAllow: /a/open\nDisallow: /*?q=\nDisallow: /end$\n"
    ok = lambda p: F.decide("example.kz", p, 200, text)["ok"]
    assert not ok("/a/x") and ok("/a/open/1") and not ok("/b?q=1") and not ok("/end") and ok("/end/more")
    assert F.decide("example.kz", "/t", 200, "User-agent: *\nDisallow: /t\nAllow: /t\n")["ok"]


def test_no_unexplained_list_of_closed_sites():
    source = (ROOT / "code/access/fetch.py").read_text(encoding="utf-8")
    assert "DENY" not in source
    assert set(F.REASSIGNED) == {"atfbank.kz"} and all(len(w) > 20 for w in F.REASSIGNED.values())


def test_program_names_itself_honestly():
    low = F.UA.lower()
    assert low.startswith(F.NAME + "/")
    for word in ("mozilla", "chrome", "safari", "googlebot", "claudebot", "claude-user", "claude-searchbot", "gptbot", "anthropic", "example.", "@", "http", "contact"):
        assert word not in low, word


def test_no_script_uses_a_disguise_or_an_invented_contact():
    bad = re.compile(r"@example\.(?:org|com|net)|(?:-A|--user-agent|User-Agent)[^\n]{0,12}Mozilla/|(?:-k|--insecure)[\"' ]+https?://|verify\s*=\s*False")
    for f in (ROOT / "code").rglob("*.py"):
        if f != pathlib.Path(__file__).resolve():
            assert not bad.search(f.read_text(encoding="utf-8")), f


class Site:
    """Подменяет сеть: отвечает заготовленными страницами и считает запросы."""

    def __init__(self, robots, pages):
        self.robots, self.pages, self.asked = robots, pages, []

    def __call__(self, url, out):
        self.asked.append(url)
        code, body = self.robots if url.endswith("/robots.txt") else self.pages.get(url, ("404", ""))
        pathlib.Path(out).write_text(body, encoding="utf-8")
        return code, url


def run(tmp_path, site, *urls):
    clock, slept = [1000.0], []

    def sleep(s):
        slept.append(s)
        clock[0] += s
    return [F.fetch(u, tmp_path / "p.html", state=tmp_path / "s", get=site, sleep=sleep, now=lambda: clock[0]) for u in urls], slept


def test_refusal_is_final_and_is_not_retried(tmp_path):
    a, b, c = ("https://x.kz/1", "https://x.kz/2", "https://x.kz/3")
    site = Site(("404", ""), {a: ("403", ""), b: ("403", ""), c: ("200", "текст")})
    r, _ = run(tmp_path, site, a, b, c)
    assert [x["cls"] for x in r] == ["owner_refusal"] * 3 and not r[2]["sent"] and c not in site.asked
    assert len(site.asked) == 3  # robots.txt и две страницы
    site = Site(("404", ""), {"https://y.kz/1": ("429", ""), "https://y.kz/2": ("200", "текст")})
    r, _ = run(tmp_path, site, "https://y.kz/1", "https://y.kz/2")
    assert not r[1]["sent"]


def test_closed_address_is_never_requested(tmp_path):
    site = Site(("200", "User-agent: *\nDisallow: /search\n"), {"https://x.kz/search?q=1": ("200", "текст")})
    r, _ = run(tmp_path, site, "https://x.kz/search?q=1")
    assert not r[0]["sent"] and site.asked == ["https://x.kz/robots.txt"]


def test_requested_pause_is_kept(tmp_path):
    a, b = "https://x.kz/1", "https://x.kz/2"
    site = Site(("200", "User-agent: *\nCrawl-delay: 10\n"), {a: ("200", "1"), b: ("200", "2")})
    r, slept = run(tmp_path, site, a, b)
    assert all(x["ok"] for x in r) and slept == [10.0, 10.0]
    site = Site(("404", ""), {"https://y.kz/1": ("200", "1")})
    assert run(tmp_path, site, "https://y.kz/1")[1] == [2.0]


def test_every_decision_is_logged_with_a_rule(tmp_path):
    site = Site(("200", "User-agent: *\nDisallow: /b\n"), {"https://x.kz/a": ("200", "1")})
    run(tmp_path, site, "https://x.kz/a", "https://x.kz/b", "ftp://x.kz/")
    import json
    log = [json.loads(x) for x in (tmp_path / "s/decisions.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(log) == 2 and all(x["ok"] or (x["cls"] and x["rule"]) for x in log)


def test_redirect_target_is_checked_before_it_is_opened(tmp_path):
    """Старый короткий адрес не открывает раздел, закрытый владельцем: так 24 декабря прочли закрытую страницу gtreview.com."""
    asked, robots = [], "User-agent: Claude-User\nDisallow: /news/*/*/\n"

    def site(url, out):
        asked.append(url)
        if url.endswith("robots.txt"):
            pathlib.Path(out).write_text(robots if "a.example" in url else "User-agent: *\nDisallow: /\n", encoding="utf-8")
            return "200", url
        pathlib.Path(out).write_text("тело", encoding="utf-8")
        return {"/": ("301", "https://a.example/news/x/y/"), "/b": ("302", "https://b.example/page"), "/c": ("301", "/open"), "/open": ("200", ""), "/loop": ("301", "/loop")}[url[len("https://a.example"):].split("?")[0]]

    go = lambda u: F.fetch(u, tmp_path / "p.html", state=tmp_path / "s", get=site, sleep=lambda s: None, now=lambda: 0)
    d = go("https://a.example/?p=1")
    assert d["cls"] == "owner_assistant" and "https://a.example/news/x/y/" not in asked
    assert go("https://a.example/b")["cls"] == "owner_robots" and "https://b.example/page" not in asked
    assert go("https://a.example/c")["ok"] and (tmp_path / "p.html").read_text(encoding="utf-8") == "тело"
    assert go("https://a.example/loop")["rule"] == "слишком много переадресаций"
    assert not go("https://a.example/news/x/y/")["sent"]


def test_refusal_before_the_request_keeps_the_old_copy(tmp_path):
    (tmp_path / "p.html").write_text("прежний документ", encoding="utf-8")
    site = Site(("200", "User-agent: *\nDisallow: /\n"), {})
    r, _ = run(tmp_path, site, "https://a.example/x")
    assert not r[0]["ok"] and (tmp_path / "p.html").read_text(encoding="utf-8") == "прежний документ"
