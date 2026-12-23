"""Отчёт прохода 35 (шаг 105). Данные — state/pass35.json; разметка — как в pass28."""
import pass28


def report(d, sources):
    return pass28.report(d, sources).replace("pass28.json", "pass35.json").replace("# Проход по открытым задачам", "# Восьмой проход по открытым задачам", 1)
