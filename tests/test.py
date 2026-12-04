from datetime import date

import pytest

from src.calc import calc_cashflow
from src.io import parse_csv
from src.models import Transaction, ValidationError


def first_cash_gap():
    start = date(2026, 6, 1)
    transactions = [
        Transaction(date(2026, 6, 2), 'expense', 30000, 'Аренда'),
        Transaction(date(2026, 6, 4), 'expense', 40000, 'Поставка'),
        Transaction(date(2026, 6, 6), 'income', 100000, 'Оплата клиента'),
    ]

    report = calc_cashflow(50000, start, transactions)

    assert report.first_gap_date == date(2026, 6, 4)
    assert report.first_gap_balance == -20000
    assert report.min_balance == -20000
    assert report.days_in_deficit == 2
    assert report.ending_balance == 80000


def test_no_cash_gap():
    start = date(2026, 6, 1)
    transactions = [
        Transaction(date(2026, 6, 2), 'income', 50000, 'Аванс'),
        Transaction(date(2026, 6, 3), 'expense', 40000, 'Расходы'),
    ]

    report = calc_cashflow(10000, start, transactions)

    assert report.first_gap_date is None
    assert report.days_in_deficit == 0
    assert report.ending_balance == 20000


def test_rejects_operation_before_start_date():
    with pytest.raises(ValidationError):
        calc_cashflow(
            initial_balance=10000,
            start_date=date(2026, 6, 5),
            transactions=[Transaction(date(2026, 6, 1), 'expense', 5000)],
        )


def test_rejects_non_positive_amount():
    with pytest.raises(ValidationError):
        Transaction(date(2026, 6, 1), 'expense', 0, 'Нулевой платёж')


def test_csv_parser_handles_semicolon_and_russian_types() -> None:
    raw = 'date;type;amount;description\n2026-06-05;поступление;15000;Заказ\n'.encode('utf-8')
    parsed = parse_csv(raw)
    assert len(parsed) == 1
    assert parsed[0].op_type == 'income'
    assert parsed[0].amount == 15000


def test_csv_parser_raises_on_invalid_date():
    raw = 'date,type,amount,description\n99-99-2026,expense,1000,Ошибка\n'.encode('utf-8')
    with pytest.raises(ValidationError):
        parse_csv(raw)