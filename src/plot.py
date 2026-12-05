from __future__ import annotations

import io

import matplotlib
import matplotlib.dates as mdates
import matplotlib.pyplot as plt

from src.models import Report

matplotlib.use("Agg")


def render_chart(report: Report) -> bytes:
    dates = [item.day for item in report.daily_balances]
    balances = [item.balance for item in report.daily_balances]

    fig, ax = plt.subplots(figsize=(10, 5), dpi=150)

    ax.plot(
        dates,
        balances,
        color="#1f77b4",
        linewidth=2.2,
        marker="o",
        markersize=5,
        label="Остаток на конец дня",
    )

    ax.axhline(0, color="#d62728", linestyle="--", linewidth=1.2, label="Нулевой уровень (0 ₽)")

    ax.fill_between(
        dates,
        balances,
        0,
        where=[b < 0 for b in balances],
        interpolate=True,
        color="#d62728",
        alpha=0.18,
        label="Зона кассового разрыва",
    )

    if report.first_gap_date is not None and report.first_gap_balance is not None:
        ax.scatter(
            [report.first_gap_date],
            [report.first_gap_balance],
            color="#b30000",
            s=95,
            zorder=5,
            label="Первый кассовый разрыв",
        )
        ax.annotate(
            f"Первый разрыв: {report.first_gap_date:%d.%m.%Y}\n"
            f"Остаток: {report.first_gap_balance:,.0f} ₽".replace(",", " "),
            xy=(report.first_gap_date, report.first_gap_balance),
            xytext=(15, -35),
            textcoords="offset points",
            fontsize=9,
            fontweight="bold",
            color="#8b0000",
            bbox={"boxstyle": "round,pad=0.35", "fc": "#fff0f0", "ec": "#d62728"},
            arrowprops={"arrowstyle": "->", "color": "#b30000", "lw": 1.5},
        )

    ax.set_title("Прогноз остатка денежных средств по дням", fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel("Дата", fontsize=10)
    ax.set_ylabel("Остаток, ₽", fontsize=10)
    ax.grid(True, linestyle=":", alpha=0.6)
    ax.legend(loc="best", fontsize=9)

    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d.%m.%Y"))
    fig.autofmt_xdate(rotation=30)
    fig.tight_layout()

    buffer = io.BytesIO()
    fig.savefig(buffer, format="png")
    plt.close(fig)
    buffer.seek(0)
    return buffer.getvalue()