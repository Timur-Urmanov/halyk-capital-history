"""Отчёт прохода 31 (шаг 101). Данные — state/pass31.json; разметка — как в pass28."""
import pass28


def report(d, sources):
    return pass28.report(d, sources).replace("pass28.json", "pass31.json").replace("# Проход по открытым задачам", "# Четвёртый проход по открытым задачам", 1)
