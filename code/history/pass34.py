"""Отчёт прохода 34 (шаг 104). Данные — state/pass34.json; разметка — как в pass28."""
import pass28


def report(d, sources):
    return pass28.report(d, sources).replace("pass28.json", "pass34.json").replace("# Проход по открытым задачам", "# Седьмой проход по открытым задачам", 1)
