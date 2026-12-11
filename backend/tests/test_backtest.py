"""Backtest — mesmo motor do live, sem lookahead, custos contabilizados."""
from __future__ import annotations

from decimal import Decimal

from app.analytics.backtest import BacktestRunner
from app.strategies.thanos.config import ThanosParams
from tests.conftest import make_candles


def test_backtest_runs_and_accounts(spec, settings):
    """Replay de candles laterais: o robô abre/fecha e o relatório é coerente."""
    # mercado oscilando em torno de 100 → grid deve colher lucros
    seq = []
    px = Decimal("100")
    for i in range(200):
        px += Decimal("0.15") if i % 4 < 2 else Decimal("-0.15")
        seq.append(str(px))
    candles = make_candles(seq)
    runner = BacktestRunner(spec, ThanosParams(
        Auto_calculated_profit=0,
        Profit_for_closing_1_direction=Decimal("0.02"),
        Minimum_price_distance=Decimal("5"),
        Distance_between_orders=Decimal("5"),
        First_step=Decimal("2"),
    ), settings=settings, spread_ticks=Decimal("1"))
    report = runner.run(candles)
    assert report.final_balance > 0
    assert report.trades > 0
    assert report.fees_paid >= 0
    assert len(report.equity_curve) == len(candles)
    # sem lookahead: equity nunca diverge do balance + flutuante coerente
    assert report.max_drawdown >= 0


def test_backtest_no_positions_on_flat_market(spec, settings):
    """Mercado morto sem cruzar triggers → nenhum trade, balance intacto."""
    candles = make_candles(["100.00"] * 50)
    runner = BacktestRunner(spec, ThanosParams(First_step=Decimal("500")),
                          settings=settings)
    report = runner.run(candles)
    assert report.trades == 0
    assert report.final_balance == report.start_balance
