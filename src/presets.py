from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

from src.models import Transaction


@dataclass(frozen=True)
class PresetScenario:

    title: str
    description: str
    initial_balance: int
    start_date: date
    transactions: list[Transaction]


def get_presets(today: date | None = None) -> dict[str, PresetScenario]:

    base = today or date.today()

    return {
        'Кофейня (есть кассовый разрыв)': PresetScenario(
            'Кофейня (есть кассовый разрыв)',
            'Крупная закупка зёрен и аренда происходят до поступления выручки с кейтеринга.',
            80000,
            base,
            [
                Transaction(base + timedelta(days=1), 'expense', 45000, 'Аренда помещения'),
                Transaction(base + timedelta(days=3), 'income', 25000, 'Выручка за выходные'),
                Transaction(base + timedelta(days=5), 'expense', 75000, 'Закупка кофе и молока'),
                Transaction(base + timedelta(days=7), 'expense', 30000, 'Зарплата бариста'),
                Transaction(base + timedelta(days=10), 'income', 110000, 'Оплата за кейтеринг'),
                Transaction(base + timedelta(days=13), 'expense', 18000, 'Коммунальные услуги'),
            ],
        ),
        'Веб-студия (без разрыва)': PresetScenario(
            'Веб-студия (без разрыва)',
            'Поэтапная предоплата от клиентов покрывает все регулярные расходы.',
            150000,
            base,
            [
                Transaction(base + timedelta(days=2), 'expense', 60000, 'Оплата подрядчикам'),
                Transaction(base + timedelta(days=4), 'income', 120000, 'Аванс за сайт'),
                Transaction(base + timedelta(days=8), 'expense', 90000, 'Зарплата команды'),
                Transaction(base + timedelta(days=12), 'income', 85000, 'Поддержка и доработки'),
                Transaction(base + timedelta(days=15), 'expense', 25000, 'Серверы и подписки'),
            ],
        ),
        'Магазин электроники (разрыв в конце месяца)': PresetScenario(
            'Магазин электроники (разрыв в конце месяца)',
            'Сначала всё стабильно, но в конце периода накладываются налоги и поставка.',
            120000,
            base,
            [
                Transaction(base + timedelta(days=2), 'income', 90000, 'Розничные продажи'),
                Transaction(base + timedelta(days=6), 'expense', 70000, 'Реклама и маркетплейсы'),
                Transaction(base + timedelta(days=9), 'income', 60000, 'Корпоративный заказ'),
                Transaction(base + timedelta(days=12), 'expense', 140000, 'Оплата партии товара'),
                Transaction(base + timedelta(days=14), 'expense', 85000, 'Налоги и аренда склада'),
            ],
        ),
    }