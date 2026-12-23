"""Отчёт прохода 33 (шаг 103). Данные — state/pass33.json; разметка — как в pass28."""
import pass28


def report(d, sources):
    return pass28.report(d, sources).replace("pass28.json", "pass33.json").replace("# Проход по открытым задачам", "# Шестой проход по открытым задачам", 1)
