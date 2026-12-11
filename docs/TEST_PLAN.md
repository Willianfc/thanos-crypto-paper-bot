# TEST_PLAN — cobertura dos 25 cenários (spec §13)

`cd backend && .venv/bin/python -m pytest -q` — **39 testes, todos verdes**.

| # | Cenário | Teste |
|---|---|---|
| 1 | Abertura BUYSTOP | `test_first_buystop_and_sellstop`, `test_buystop_fills_on_ask_cross` |
| 2 | Abertura SELLSTOP | `test_sellstop_fills_on_bid_cross` |
| 3 | Primeira entrada | `test_first_buystop_and_sellstop` |
| 4 | Entradas adicionais | `test_no_new_pending_below_grid_until_spacing` |
| 5 | Progressão de tamanho | `test_progression_sizes` |
| 6 | Distância entre ordens | `test_no_new_pending_below_grid_until_spacing` |
| 7 | Reposicionamento de pendentes | `test_pending_chases_price_down` |
| 8 | RSI on/off | `test_rsi_gate_*`, `test_rsi_disabled_default` |
| 9 | Fechamento por lucro da direção | `test_direction_profit_close` |
| 10 | Fechamento coletivo | `test_combined_close_positive`, `test_combined_close_not_triggered_below_target` |
| 11 | Fechamento individual via trailing | `test_corrected_trailing_closes_only_hit_entry` |
| 12 | Trailing sem afetar outras entradas | `test_corrected_trailing_protects_unprofited_entry`, `test_trailing_ratchet_never_widens` |
| 13 | Rejeição por margem | `test_margin_reject_on_fill`, `test_min_size_reject` |
| 14 | Bloqueio de exposição | `test_max_simultaneous_assets` |
| 15 | Limite de perda diária | `test_daily_loss_limit_blocks_entries` |
| 16 | Reinicialização durante operação | `test_restart_recovers_state` |
| 17 | Recuperação de ordens virtuais | `test_restart_recovers_state` |
| 18 | Desconexão Gate.io | `test_stale_data_blocks_execution` + bloqueio automático via staleness |
| 19 | Dados desatualizados | `test_stale_data_blocks_execution` |
| 20 | Contabilidade de taxas | `test_fees_on_open_and_close` |
| 21 | Contabilidade de funding | `test_funding_accounting` |
| 22 | Drawdown sobre equity | `test_drawdown_tracking` |
| 23 | Long+Short simultâneos | `test_long_short_simultaneous` |
| 24 | Scanner com inelegíveis | `test_scanner_rejects_ineligible`, `test_scanner_accepts_good_asset` |
| 25 | Integridade/idempotência | `test_idempotent_order_key`, `test_no_double_close`, `test_position_never_without_ledger` |

Extras: `test_direction_loss_close`, `test_max_allowed_loss_blocks_direction`,
`test_trailing_history_recorded`, `test_trailing_off_by_default`,
`test_trading_hours`, `test_rsi_function`, `test_backtest_*`.

Fixtures determinísticas em `conftest.py`: contrato sintético (tick 0.01,
quanto 0.01), cache de mercado injetável, sqlite em memória.
