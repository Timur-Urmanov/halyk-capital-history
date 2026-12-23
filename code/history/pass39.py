"""Отчёт прохода 39 (шаг 109). Данные — state/pass39.json; разметка — как в pass28."""
import pass28


def report(d, sources):
    return pass28.report(d, sources).replace("pass28.json", "pass39.json").replace("# Проход по открытым задачам", "# Двенадцатый проход по открытым задачам", 1)
