"""Отчёт прохода 38 (шаг 108). Данные — state/pass38.json; разметка — как в pass28."""
import pass28


def report(d, sources):
    return pass28.report(d, sources).replace("pass28.json", "pass38.json").replace("# Проход по открытым задачам", "# Одиннадцатый проход по открытым задачам", 1)
