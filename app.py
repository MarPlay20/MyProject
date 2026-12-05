from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

import streamlit as st

from src.calc import calc_cashflow
from src.io import parse_csv
from src.models import CashFlowError, OperationType, Transaction, Report
from src.plot import render_chart
from src.presets import get_presets


def format_rub(value: int) -> str:
    return f'{value} ₽'


def init_state():

    if 'manual_transactions' not in st.session_state:
        today = date.today()
        st.session_state['manual_transactions'] = [
            Transaction(today + timedelta(days=2), 'expense', 40000, 'Аренда'),
            Transaction(today + timedelta(days=4), 'income', 30000, 'Выручка')
        ]


def render_manual_input(start_date: date) -> list[Transaction]:

    st.subheader('Список запланированных операций')

    with st.form('add_operation_form', clear_on_submit=True):
        col1, col2, col3, col4 = st.columns([2, 2, 2, 3])
        with col1:
            op_date = st.date_input('Дата операции', value=start_date + timedelta(days=1), format='DD.MM.YYYY')
        with col2:
            op_label = st.selectbox('Тип', ['Поступление (+)', 'Платёж (−)'])
        with col3:
            amount = st.number_input('Сумма, ₽', min_value=-1000000, value=10000, step=1000)
        with col4:
            description = st.text_input('Комментарий', placeholder='Например: аренда или оплата клиента')

        submitted = st.form_submit_button('Добавить операцию')
        if submitted:
            if 'Поступление' in op_label:
                op_type: OperationType = 'income'
            else:
                op_type: OperationType = 'expense'
            try:
                tx = Transaction(op_date, op_type, amount, description.strip())
                st.session_state['manual_transactions'].append(tx)
                st.success('Операция добавлена.')
            except CashFlowError as exc:
                st.error(str(exc))

    transactions: list[Transaction] = st.session_state['manual_transactions']

    if len(transactions) > 0:
        for idx, tx in enumerate(transactions):
            c1, c2, c3, c4, c5 = st.columns([2, 2, 2, 3, 1])
            c1.write(tx.op_date.strftime('%d.%m.%Y'))
            if tx.op_type == 'income':
                c2.write('Поступление')
            else:
                c2.write('Платёж')
            c3.write(format_rub(tx.amount))
            if tx.description != '':
                c4.write(tx.description)
            else:
                c4.write('-')
            if c5.button('✕', key=f'del_{idx}', help='Удалить операцию'):
                transactions.pop(idx)
                st.rerun()

        if st.button('Очистить все операции'):
            st.session_state['manual_transactions'] = []
            st.rerun()
    else:
        st.info('Список операций пуст. Добавьте хотя бы одну операцию выше.')

    return list(transactions)


def show_header():
    st.title('Прогноз остатка и контроль кассовых разрывов')
    st.write('Введите текущий остаток и запланированные поступления/платежи - программа построит график по дням и отметит первую дату, когда денег не хватит.')


def read_balance_and_date(default_balance: int, default_date: date) -> tuple[int, date]:
    col_b, col_d = st.columns(2)
    with col_b:
        initial_balance = st.number_input('Текущий остаток, ₽', value=default_balance, step=5000)
    with col_d:
        start_date = st.date_input('Дата начала расчёта', value=default_date, format='DD.MM.YYYY')
    return initial_balance, start_date


def read_preset_input() -> tuple[int, date, list[Transaction]]:
    presets = get_presets()
    selected_name = st.selectbox('Выберите сценарий:', list(presets.keys()))
    preset = presets[selected_name]
    st.caption(preset.description)

    initial_balance, start_date = read_balance_and_date(int(preset.initial_balance), preset.start_date)
    return initial_balance, start_date, preset.transactions


def read_manual_input() -> tuple[int, date, list[Transaction]]:
    initial_balance, start_date = read_balance_and_date(50000, date.today())
    transactions = render_manual_input(start_date)
    return initial_balance, start_date, transactions


def read_csv_input() -> tuple[int, date, list[Transaction]] | None:
    initial_balance, start_date = read_balance_and_date(100000, date(2026, 6, 1))

    sample_path = Path('data/sample_cashflow.csv')
    if sample_path.exists():
        st.download_button(
            label='Скачать пример CSV-файла',
            data=sample_path.read_bytes(),
            file_name='sample_cashflow.csv',
            mime='text/csv',
        )

    uploaded = st.file_uploader('Загрузите CSV-файл (date, type, amount, description)', type=['csv'])
    if uploaded is None:
        st.info('Загрузите CSV-файл, чтобы построить прогноз.')
        return None

    try:
        transactions = parse_csv(uploaded.getvalue())
    except CashFlowError as exc:
        st.error(f'Ошибка в файле: {exc}')
        return None

    st.success(f'Загружено операций: {len(transactions)}')
    return initial_balance, start_date, transactions


def read_input(mode: str) -> tuple[int, date, list[Transaction]] | None:
    if mode == 'Готовый сценарий':
        return read_preset_input()
    if mode == 'Ввести вручную':
        return read_manual_input()
    return read_csv_input()


def build_table_rows(report: Report) -> list[dict[str, str]]:
    return [
        {
            'Дата': item.day.strftime('%d.%m.%Y'),
            'Поступления': format_rub(item.income),
            'Платежи': format_rub(item.expense),
            'Остаток на конец дня': format_rub(item.balance),
            'Статус': 'Дефицит' if item.balance < 0 else 'ОК',
        }
        for item in report.daily_balances
    ]


def show_gap_status(report: Report) -> None:
    if report.first_gap_date is not None and report.first_gap_balance is not None:
        deficit_to_cover = abs(report.min_balance)
        st.error(
            f'Обнаружен кассовый разрыв! Первая дата нехватки денег: '
            f'**{report.first_gap_date:%d.%m.%Y}** '
            f'(остаток: {format_rub(report.first_gap_balance)}). '
            f'Чтобы полностью закрыть разрыв за период, потребуется минимум '
            f'**{format_rub(deficit_to_cover)}**.'
        )
    else:
        st.success(
            'Кассовых разрывов не обнаружено — денежных средств хватает на все запланированные платежи.'
        )


def show_metrics(report: Report):
    m1, m2, m3, m4 = st.columns(4)
    m1.metric(
        'Первая дата разрыва',
        report.first_gap_date.strftime('%d.%m.%Y') if report.first_gap_date else 'Нет',
    )
    m2.metric(
        'Минимальный остаток',
        format_rub(report.min_balance),
        help=f'Достигается {report.min_balance_date:%d.%m.%Y}',
    )
    m3.metric('Дней в минусе', str(report.days_in_deficit))
    m4.metric('Итоговый остаток', format_rub(report.ending_balance))


def show_chart(report: Report):
    png_bytes = render_chart(report)
    st.image(png_bytes, caption='График остатка денежных средств по дням', use_container_width=True)
    st.download_button(
        label='Скачать график (PNG)',
        data=png_bytes,
        file_name='cashflow_chart.png',
        mime='image/png',
    )


def show_daily_table(report: Report):
    with st.expander('Показать таблицу остатков по дням'):
        st.dataframe(build_table_rows(report), use_container_width=True, hide_index=True)


def show_report(report: Report):
    show_gap_status(report)
    show_metrics(report)
    show_chart(report)
    show_daily_table(report)


def main():
    st.set_page_config(page_title='Прогноз кассового разрыва', layout='wide')
    init_state()

    show_header()

    mode = st.radio('Способ ввода данных:', ['Готовый сценарий', 'Ввести вручную', 'Загрузить CSV-файл'], horizontal=True)

    data = read_input(mode)
    if data is None:
        return
    initial_balance, start_date, transactions = data

    st.divider()

    try:
        report = calc_cashflow(initial_balance, start_date, transactions)
    except CashFlowError as exc:
        st.error(f'Не удалось выполнить расчёт: {exc}')
        return

    show_report(report)

if __name__ == '__main__':
    main()