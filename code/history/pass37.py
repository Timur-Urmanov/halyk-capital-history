"""Отчёт прохода 37 (шаг 107). Данные — state/pass37.json; разметка — как в pass28."""
import pass28


def report(d, sources):
    return pass28.report(d, sources).replace("pass28.json", "pass37.json").replace("# Проход по открытым задачам", "# Десятый проход по открытым задачам", 1)
