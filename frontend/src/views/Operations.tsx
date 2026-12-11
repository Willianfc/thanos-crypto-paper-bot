import { useQuery } from "@tanstack/react-query";
import { api, Entry } from "../api";
import { Badge, fmt, Money, Panel, Td, Th } from "../components";

function EntryRow({ e }: { e: Entry }) {
  return (
    <tr className="hover:bg-term-border/30">
      <Td>#{e.id}</Td>
      <Td>{e.symbol}</Td>
      <Td>
        <Badge ok={e.direction === "long"}>{e.direction.toUpperCase()}</Badge>
      </Td>
      <Td>
        {e.qty_remaining}/{e.qty_original}
      </Td>
      <Td>{fmt(e.entry_price, 6)}</Td>
      <Td>{fmt(e.stop_loss, 6)}</Td>
      <Td>{fmt(e.take_profit, 6)}</Td>
      <Td>{fmt(e.margin_allocated)}</Td>
      <Td>
        <Money v={e.realized_pnl} />
      </Td>
      <Td>cesta #{e.basket_id}</Td>
      <Td>{new Date(e.opened_at).toLocaleString("pt-BR")}</Td>
      <Td>{e.closed_at ? new Date(e.closed_at).toLocaleString("pt-BR") : "—"}</Td>
      <Td className="text-term-muted">{e.close_reason ?? "—"}</Td>
    </tr>
  );
}

export default function Operations() {
  const { data } = useQuery({ queryKey: ["operations"], queryFn: api.operations });
  const d = data ?? { pending_orders: [], open_entries: [], history: [] };

  return (
    <div className="space-y-4">
      <Panel title={`Ordens pendentes (${d.pending_orders.length})`}>
        <table className="w-full text-xs">
          <thead>
            <tr>
              <Th>ID</Th><Th>Ativo</Th><Th>Lado</Th><Th>Tipo</Th>
              <Th>Trigger</Th><Th>Contratos</Th><Th>Criada</Th>
            </tr>
          </thead>
          <tbody>
            {d.pending_orders.map((o) => (
              <tr key={o.id} className="hover:bg-term-border/30">
                <Td>#{o.id}</Td>
                <Td>{o.symbol}</Td>
                <Td>
                  <Badge ok={o.side === "long"}>
                    {o.side === "long" ? "BUYSTOP" : "SELLSTOP"}
                  </Badge>
                </Td>
                <Td>{o.kind}</Td>
                <Td>{fmt(o.trigger_price, 6)}</Td>
                <Td>{o.size_contracts}</Td>
                <Td>{new Date(o.created_at).toLocaleString("pt-BR")}</Td>
              </tr>
            ))}
          </tbody>
        </table>
      </Panel>

      <Panel title={`Posições abertas (${d.open_entries.length})`}>
        <EntryTable rows={d.open_entries} />
      </Panel>

      <Panel title={`Histórico (${d.history.length})`}>
        <EntryTable rows={d.history} />
      </Panel>
    </div>
  );
}

function EntryTable({ rows }: { rows: Entry[] }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-xs">
        <thead>
          <tr>
            <Th>ID</Th><Th>Ativo</Th><Th>Direção</Th><Th>Qtd</Th>
            <Th>Entrada</Th><Th>SL</Th><Th>TP</Th><Th>Margem</Th>
            <Th>PnL</Th><Th>Cesta</Th><Th>Abertura</Th><Th>Fechamento</Th><Th>Motivo</Th>
          </tr>
        </thead>
        <tbody>
          {rows.map((e) => (
            <EntryRow key={e.id} e={e} />
          ))}
          {!rows.length && (
            <tr>
              <Td className="text-term-muted" colSpan={13}>vazio</Td>
            </tr>
          )}
        </tbody>
      </table>
    </div>
  );
}
