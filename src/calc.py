from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta

from src.models import Report, DailyBalance, Transaction, ValidationError


def validate_input(initial_balance: int, start_date: date, transactions: list[Transaction]):

    if not isinstance(initial_balance, int):
        raise ValidationError('Начальный остаток должен быть числом.')

    for tx in transactions:
        if tx.op_date < start_date:
            raise ValidationError(f"Операция '{tx.description or 'без названия'}' от {tx.op_date:%d.%m.%Y} раньше даты начала расчёта ({start_date:%d.%m.%Y}).")


def sum_by_day(transactions: list[Transaction]) -> tuple[dict[date, int], dict[date, int]]:
    daily_income: dict[date, int] = defaultdict(int)
    daily_expense: dict[date, int] = defaultdict(int)

    for tx in transactions:
        if tx.op_type == 'income':
            daily_income[tx.op_date] += tx.amount
        else:
            daily_expense[tx.op_date] += tx.amount

    return daily_income, daily_expense


def calc_cashflow(initial_balance: int, start_date: date, transactions: list[Transaction]) -> Report:
    
    validate_input(initial_balance, start_date, transactions)

    daily_income, daily_expense = sum_by_day(transactions)

    end_date = max((tx.op_date for tx in transactions), default=start_date)

    daily_balances: list[DailyBalance] = []
    current_balance = initial_balance
    current_day = start_date

    first_gap_date: date | None = None
    first_gap_balance: int | None = None
    days_in_deficit = 0

    while current_day <= end_date:
        inc = daily_income[current_day]
        exp = daily_expense[current_day]
        current_balance = current_balance + inc - exp

        daily_balances.append(DailyBalance(current_day, inc, exp, current_balance))

        if current_balance < 0:
            days_in_deficit += 1
            if first_gap_date is None:
                first_gap_date = current_day
                first_gap_balance = current_balance

        current_day += timedelta(days=1)

    min_entry = min(daily_balances, key=lambda x: x.balance)

    return Report(
        daily_balances,
        first_gap_date,
        first_gap_balance,
        min_entry.balance,
        min_entry.day,
        daily_balances[-1].balance,
        days_in_deficit,
    )