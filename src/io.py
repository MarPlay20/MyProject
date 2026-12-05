from __future__ import annotations

import csv
import io
from datetime import date, datetime

from src.models import OperationType, Transaction, ValidationError


TYPE_ALIASES: dict[str, OperationType] = {'income': 'income', 'поступление': 'income', 'доход': 'income', '+': 'income', 'expense': 'expense', 'платёж': 'expense', 'платеж': 'expense', 'расход': 'expense', '-': 'expense'}

REQUIRED_COLUMNS = {'date', 'type', 'amount'}


def parse_csv(raw_bytes: bytes) -> list[Transaction]:

    try:
        text = raw_bytes.decode('utf-8-sig').strip()
    except UnicodeDecodeError as exc:
        raise ValidationError('Не удалось прочитать файл. Сохраните CSV в кодировке UTF-8.') from exc

    if not text:
        raise ValidationError('Загруженный файл пуст.')

    first_line = text.splitlines()[0]
    delimiter = ';' if first_line.count(';') > first_line.count(',') else ','

    reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)
    if not reader.fieldnames:
        raise ValidationError('В CSV-файле отсутствуют заголовки столбцов.')

    normalized_headers = {h.strip().lower() for h in reader.fieldnames if h}
    missing = REQUIRED_COLUMNS - normalized_headers
    if missing:
        raise ValidationError(f'В файле не хватает обязательных столбцов: {', '.join(sorted(missing))}. Нужны столбцы: date, type, amount (и опционально description).')

    transactions: list[Transaction] = []
    for row_num, raw_row in enumerate(reader, start=2):
        row = {(k.strip().lower() if k else ''): (v.strip() if v else '') for k, v in raw_row.items()}

        if not any(row.values()):
            continue

        try:
            op_date = datetime.strptime(row['date'], '%d.%m.%Y').date()
        except ValueError:
            try:
                op_date = date.fromisoformat(row['date'])
            except ValueError as exc:
                raise ValidationError(f"Строка {row_num}: неверный формат даты '{row['date']}'. Используйте ДД.ММ.ГГГГГ (например, 15.06.2026).") from exc

        raw_type = row['type'].lower()
        if raw_type not in TYPE_ALIASES:
            raise ValidationError(f"Строка {row_num}: неизвестный тип '{row['type']}'. Укажите income/expense или поступление/платёж.")

        raw_amount = row['amount'].replace(' ', '').replace(',', '.')
        try:
            amount = float(raw_amount)
        except ValueError as exc:
            raise ValidationError(f"Строка {row_num}: сумма '{row['amount']}' не является числом.") from exc

        description = row.get('description', '')
        transactions.append(Transaction(op_date=op_date, op_type=TYPE_ALIASES[raw_type], amount=amount, description=description))

    if not transactions:
        raise ValidationError('В файле не найдено ни одной операции.')

    return transactions