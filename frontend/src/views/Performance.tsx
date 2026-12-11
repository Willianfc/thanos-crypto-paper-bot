import { useQuery } from "@tanstack/react-query";
import { api } from "../api";
import { fmt, Money, Panel, Td, Th } from "../components";

export default function Performance() {
  const { data } = useQuery({ queryKey: ["performance"], queryFn: api.performance });
  const rows = data ?? [];

  return (
    <Panel title="Desempenho por ativo">
      <div className="overflow-x-auto">
        <table className="w-full text-xs">
          <thead>
            <tr>
              <Th>Ativo</Th><Th>Trades</Th><Th>Vitórias</Th><Th>Acerto %</Th>
              <Th>PnL líquido</Th><Th>Custos</Th><Th>Max DD</Th>
              <Th>Margem máx</Th><Th>Seq. perdas</Th><Th>Duração média</Th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => {
              const wr = r.trades ? (100 * r.wins) / r.trades : 0;
              const avgDur = r.trades ? r.total_duration_s / r.trades : 0;
              return (
                <tr key={r.symbol} className="hover:bg-term-border/30">
                  <Td className="font-semibold">{r.symbol}</Td>
                  <Td>{r.trades}</Td>
                  <Td>
                    {r.wins}/{r.losses}
                  </Td>
                  <Td>{fmt(wr, 1)}%</Td>
                  <Td>
                    <Money v={r.realized_pnl} />
                  </Td>
                  <Td>{fmt(r.costs)}</Td>
                  <Td>
                    <Money v={r.max_drawdown} />
                  </Td>
                  <Td>{fmt(r.max_margin)}</Td>
                  <Td>{r.max_loss_streak}</Td>
                  <Td>{fmt(avgDur / 60, 1)} min</Td>
                </tr>
              );
            })}
            {!rows.length && (
              <tr>
                <Td className="text-term-muted" colSpan={10}>
                  Sem dados ainda.
                </Td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </Panel>
  );
}
