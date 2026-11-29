from datetime import date

def get_period_end(period_year: int, period_month: int) -> date:
    # возвращает первое число следующего месяца (эксклюзивная верхняя граница периода)
    if period_month == 12:
        return date(period_year + 1, 1, 1)
    return date(period_year, period_month + 1, 1)