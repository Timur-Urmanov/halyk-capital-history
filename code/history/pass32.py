"""Отчёт прохода 32 (шаг 102). Данные — state/pass32.json; разметка — как в pass28."""
import pass28


def report(d, sources):
    return pass28.report(d, sources).replace("pass28.json", "pass32.json").replace("# Проход по открытым задачам", "# Пятый проход по открытым задачам", 1)
