"""Отчёт прохода 30 (шаг 100). Данные — state/pass30.json; разметка — как в pass28."""
import pass28


def report(d, sources):
    return pass28.report(d, sources).replace("pass28.json", "pass30.json").replace("# Проход по открытым задачам", "# Третий проход по открытым задачам", 1)
