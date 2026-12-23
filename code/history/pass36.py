"""Отчёт прохода 36 (шаг 106). Данные — state/pass36.json; разметка — как в pass28."""
import pass28


def report(d, sources):
    return pass28.report(d, sources).replace("pass28.json", "pass36.json").replace("# Проход по открытым задачам", "# Девятый проход по открытым задачам", 1)
