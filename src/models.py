from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Literal

OperationType = Literal['income', 'expense']


class CashFlowError(Exception):
    pass


class ValidationError(CashFlowError):
    pass


@dataclass(frozen=True)
class Transaction:

    op_date: date
    op_type: OperationType
    amount: int
    description: str = ''

    def __post_init__(self):
        if self.op_type not in ('income', 'expense'):
            raise ValidationError(f"Неизвестный тип операции: '{self.op_type}'. Допустимы 'income' или 'expense'.")
        if self.amount <= 0:
            raise ValidationError(f'Сумма операции должна быть строго больше нуля.')

@dataclass(frozen=True)
class DailyBalance:

    day: date
    income: int
    expense: int
    balance: int


@dataclass(frozen=True)
class Report:

    daily_balances: list[DailyBalance]
    first_gap_date: date | None
    first_gap_balance: int | None
    min_balance: int
    min_balance_date: date
    ending_balance: int
    days_in_deficit: int