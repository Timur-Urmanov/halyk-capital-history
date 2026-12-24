#!/usr/bin/env python3
"""Чтение одной открытой страницы: python code/access/fetch.py URL ФАЙЛ

Каждый отказ относится к одному классу и называет конкретное правило:
  owner_robots     — robots.txt закрывает адрес для всех программ («*») или для этой программы по имени;
  owner_assistant  — robots.txt отдельно закрывает чтение программой-помощником по просьбе пользователя;
  owner_signal     — владелец указал ai-input=no;
  owner_refusal    — страница ответила 401, 403, 429 или 451;
  technical        — сайт не отвечает;
  unsafe           — домен сменил хозяина (список REASSIGNED, с причиной).
Правила обучающих роботов (ClaudeBot, GPTBot и других) к этому чтению не относятся.
Программа называет себя собственным именем, не выдаёт себя за браузер или чужого робота и не указывает контакт, которого нет.
Код выхода: 0 — страница сохранена, 3 — запрос не отправлен, 4 — страница не отдана."""
import fcntl
import json
import os
import pathlib
import re
import subprocess
import sys
import time
from urllib.parse import urljoin, urlsplit

NAME = "open-records-reader"
UA = f"{NAME}/1.0 (independent script run by an AI assistant at a user's request; single public pages; no crawling, no training)"
ASSISTANT = "claude-user"  # запрет для этого имени обращён к чтению по просьбе пользователя, поэтому соблюдается, хотя программа этим роботом не является
REASSIGNED = {"atfbank.kz": "банка больше нет, домен занят посторонним сайтом"}
PAUSE, MAX_PAUSE, MAX_HOPS = 2.0, 120.0, 4
STATE = pathlib.Path(os.environ.get("ACCESS_STATE") or pathlib.Path.home() / ".cache" / NAME)


def parse(text):
    """robots.txt → [(имена, [(правило, значение)])]; HTML вместо правил — правил нет."""
    if text.lstrip()[:1] == "<":
        return []
    groups, names, last = [], [], False
    for line in text.splitlines():
        line = line.split("#")[0].strip()
        if ":" not in line:
            continue
        key, value = [x.strip() for x in line.split(":", 1)]
        key = key.lower()
        if key == "user-agent":
            if not last:
                names = []
                groups.append((names, []))
            names.append(value.lower())
            last = True
        elif groups and key in ("allow", "disallow", "crawl-delay"):
            groups[-1][1].append((key, value))
            last = False
    return groups


def group(groups, name):
    """Правила группы с этим именем (RFC 9309, 2.2.1); None — такой группы нет."""
    found = [rules for names, rules in groups if name in names]
    return [r for rules in found for r in rules] if found else None


def match(rules, path):
    """(можно, сработавшая строка, пауза): выигрывает самое длинное правило, при равенстве — разрешение."""
    delay, best = PAUSE, (-1, True, "")
    for key, value in rules:
        if key == "crawl-delay":
            try:
                delay = max(delay, float(value))
            except ValueError:
                pass
            continue
        if not value:
            continue
        end = value.endswith("$")
        pattern = "".join(".*" if c == "*" else re.escape(c) for c in (value[:-1] if end else value)) + ("$" if end else "")
        if re.match(pattern, path):
            best = max(best, (len(value), key == "allow", f"{key.capitalize()}: {value}"))
    return best[1], best[2], delay


def decide(host, path, status, text=""):
    """Решение до запроса страницы: dict(ok, cls, rule, delay)."""
    host = host.lower()
    for domain, why in REASSIGNED.items():
        if host == domain or host.endswith("." + domain):
            return dict(ok=False, cls="unsafe", rule=why, delay=PAUSE)
    status = str(status)
    if status == "429":
        return dict(ok=False, cls="owner_refusal", rule="robots.txt ответил 429", delay=PAUSE)
    if status != "200" and not status.startswith("4"):
        return dict(ok=False, cls="technical", rule=f"robots.txt ответил {status}", delay=PAUSE)
    if status != "200":  # RFC 9309, 2.3.1.3: при ответе 4xx правил нет, решает ответ самой страницы
        return dict(ok=True, cls="", rule="", delay=PAUSE)
    groups = parse(text)
    signal = re.search(r"(?im)^content-signal:.*\bai-input=no\b.*$", text)
    if groups and signal:
        return dict(ok=False, cls="owner_signal", rule=signal[0].strip(), delay=PAUSE)
    own, everyone = group(groups, NAME), group(groups, "*")
    ok, rule, delay = match(own if own is not None else everyone or [], path)
    if not ok:
        return dict(ok=False, cls="owner_robots", rule=f"User-agent: {NAME if own is not None else '*'}; {rule}", delay=delay)
    helper = group(groups, ASSISTANT)
    if helper is not None:
        ok, rule, _ = match(helper, path)
        if not ok:
            return dict(ok=False, cls="owner_assistant", rule=f"User-agent: {ASSISTANT}; {rule}", delay=delay)
    return dict(ok=True, cls="", rule="", delay=delay)


def curl(url, out):
    """Один запрос с настоящим именем программы; проверка сертификата не отключается.

    Переадресация страницы не выполняется, а возвращается: новый адрес сначала проверяют по правилам его сайта.
    Для самого robots.txt она допустима (RFC 9309, 2.3.1.2)."""
    follow = ["-L", "--max-redirs", "5"] if urlsplit(url).path == "/robots.txt" else []
    r = subprocess.run(["curl", "-A", UA, "-sS", *follow, "-m", "90", "-o", str(out), "-w", "%{http_code} " + ("%{url_effective}" if follow else "%{redirect_url}"), url],
                       capture_output=True, text=True)
    code, _, final = r.stdout.partition(" ")
    return code or "000", final


def fetch(url, out, state=None, get=curl, sleep=time.sleep, now=time.time):
    """Страница и до четырёх переадресаций; каждый адрес проходит ту же проверку, что и первый."""
    for _ in range(MAX_HOPS + 1):
        d = step(url, out, state, get, sleep, now)
        if not d.get("next"):
            break
        url = d["next"]
    else:
        d = dict(ok=False, cls="technical", rule="слишком много переадресаций", sent=True)
    if not d["ok"] and d["sent"]:  # тело отказа или переадресации — не документ; без запроса прежний файл не трогаем
        pathlib.Path(out).unlink(missing_ok=True)
    return d


def step(url, out, state, get, sleep, now):
    state = pathlib.Path(state or STATE)
    state.mkdir(parents=True, exist_ok=True)
    u = urlsplit(url)
    if u.scheme not in ("http", "https") or not u.hostname:
        return dict(ok=False, cls="technical", rule="адрес не http(s)", sent=False)
    host = u.hostname.lower()
    with open(state / (host + ".json"), "a+", encoding="utf-8") as f:  # одна очередь на сайт
        fcntl.flock(f, fcntl.LOCK_EX)
        f.seek(0)
        s = json.loads(f.read() or "{}")

        def save():
            f.seek(0)
            f.truncate()
            json.dump(s, f, ensure_ascii=False)
            f.flush()

        def end(**d):
            with open(state / "decisions.jsonl", "a", encoding="utf-8") as log:
                log.write(json.dumps(dict(url=url, time=int(now()), **d), ensure_ascii=False) + "\n")
            return d

        if s.get("stop"):
            return end(ok=False, cls="owner_refusal", rule=s["stop"], sent=False)
        robots = state / (host + ".robots")
        if "robots" not in s:
            s["robots"], _ = get(f"{u.scheme}://{u.netloc}/robots.txt", robots)
            s["t"] = now()
            save()
        text = robots.read_text(encoding="utf-8", errors="replace") if s["robots"] == "200" and robots.exists() else ""
        d = decide(host, (u.path or "/") + ("?" + u.query if u.query else ""), s["robots"], text)
        if not d["ok"]:
            return end(ok=False, cls=d["cls"], rule=d["rule"], sent=False)
        if d["delay"] > MAX_PAUSE:
            return end(ok=False, cls="owner_robots", rule=f"Crawl-delay: {d['delay']:g}", sent=False)
        sleep(max(0, s.get("t", 0) + d["delay"] - now()))
        pathlib.Path(out).parent.mkdir(parents=True, exist_ok=True)
        code, final = get(url, out)
        s["t"] = now()
        if code in ("401", "403", "429", "451"):  # отказ не обходится: ни другим именем, ни повтором
            s["fail"] = s.get("fail", 0) + 1
            if code == "429" or s["fail"] >= 2:
                s["stop"] = f"сайт ответил {code}"
        save()
        if code in ("301", "302", "303", "307", "308") and final:
            return end(ok=False, cls="", rule="переадресация", sent=True, code=code, next=urljoin(url, final))
        if code.startswith("2"):
            return end(ok=True, cls="", rule="", sent=True, code=code, final=url)
        refusal = code in ("401", "403", "429", "451")
        return end(ok=False, cls="owner_refusal" if refusal else "technical", rule=f"страница ответила {code}", sent=True, code=code, final=url)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    r = fetch(sys.argv[1], sys.argv[2])
    if r["ok"]:
        print(r["code"], r["final"], pathlib.Path(sys.argv[2]).stat().st_size)
        sys.exit(0)
    print("НЕ СОХРАНЕНО:", r["cls"], "|", r["rule"])
    sys.exit(4 if r["sent"] else 3)
