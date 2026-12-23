"""Отчёт прохода 29 (шаг 99): ответы, расчёты акций и денег, состояние очереди. Данные — state/pass29.json; разметка — как в pass28."""
import pass28


def report(d, sources):
    return pass28.report(d, sources).replace("pass28.json", "pass29.json").replace("# Проход по открытым задачам", "# Второй проход по открытым задачам", 1)
