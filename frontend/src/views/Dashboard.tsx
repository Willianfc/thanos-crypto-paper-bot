import { useQuery } from "@tanstack/react-query";
import {
  Area, AreaChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import { api } from "../api";
import { Badge, fmt, Money, Panel, StatCard } from "../components";

export default function Dashboard() {
  const { data: ov } = useQuery({ queryKey: ["overview"], queryFn: api.overview });
  const { data: eq } = useQuery({ queryKey: ["equity"], queryFn: api.equity });

  if (!ov) return <div className="text-term-muted">Carregando…</div>;

  const chart = (eq ?? []).map((p) => ({
    ts: new Date(p.ts).toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" }),
    equity: parseFloat(p.equity),
    balance: parseFloat(p.balance),
  }));

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-3">
        <Badge ok={ov.bot_status === "running"}>{ov.bot_status.toUpperCase()}</Badge>
        <Badge ok={null}>{ov.trading_mode}</Badge>
        <span className="text-[11px] text-term-muted">
          Último dado: {ov.last_market_update ? new Date(ov.last_market_update).toLocaleTimeString("pt-BR") : "—"}
        </span>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 xl:grid-cols-6 gap-3">
        <StatCard label="Saldo virtual" value={`$ ${fmt(ov.balance)}`} />
        <StatCard label="Equity" value={`$ ${fmt(ov.equity)}`} />
        <StatCard label="Lucro realizado" value={<Money v={ov.realized_pnl} />} />
        <StatCard label="Lucro flutuante" value={<Money v={ov.unrealized_pnl} />} />
        <StatCard label="Resultado líquido" value={<Money v={ov.net_result} />} />
        <StatCard label="Drawdown" value={<Money v={ov.drawdown} />} />
        <StatCard label="Margem utilizada" value={`$ ${fmt(ov.margin_used)}`} />
        <StatCard label="Margem livre" value={`$ ${fmt(ov.free_margin)}`} />
        <StatCard label="Exposição" value={`$ ${fmt(ov.exposure)}`} />
        <StatCard
          label="Posições abertas"
          value={`${ov.open_entries}`}
          hint={`${ov.long_entries} long / ${ov.short_entries} short`}
        />
        <StatCard label="Pendentes" value={ov.pending_orders} />
        <StatCard label="Ativos" value={ov.assets.join(", ") || "—"} />
      </div>

      <Panel title="Equity × Balance">
        <div className="h-72">
          <ResponsiveContainer>
            <AreaChart data={chart}>
              <CartesianGrid stroke="#1e2735" strokeDasharray="3 3" />
              <XAxis dataKey="ts" stroke="#6b7a90" fontSize={11} />
              <YAxis stroke="#6b7a90" fontSize={11} domain={["auto", "auto"]} />
              <Tooltip
                contentStyle={{ background: "#11161f", border: "1px solid #1e2735", fontSize: 12 }}
              />
              <Legend />
              <Area type="monotone" dataKey="equity" stroke="#29b6f6" fill="#29b6f620" name="Equity" />
              <Area type="monotone" dataKey="balance" stroke="#26a69a" fill="#26a69a20" name="Balance" />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </Panel>
    </div>
  );
}
