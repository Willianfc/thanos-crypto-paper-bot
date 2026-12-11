import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../api";
import { Badge, Panel } from "../components";

const GROUPS: [string, string[]][] = [
  ["Entradas", ["Allow_BUY", "Allow_SELL", "EA_makes_first_order", "Open_order_on_trend",
    "First_step", "Minimum_price_distance", "Move_step", "Distance_between_orders"]],
  ["Tamanho", ["Order_lotsize", "base_contracts", "Increase_lotsize_by",
    "Multiply_lotsize_by", "Round_lotsize_to_decimals"]],
  ["Fechamento", ["Profit_for_closing_2_directions", "Profit_for_closing_1_direction",
    "Auto_calculated_profit", "Loss_for_closing", "Maximum_allowed_loss",
    "Close_loss_by_drawdown"]],
  ["Trailing", ["trailing_mode", "Trailing_type", "Trailing_step", "Minimum_trailing_profit",
    "Padding_by_fractals_or_candles", "Timeframe_fractals_or_candles"]],
  ["SL/TP", ["Stoploss", "Takeprofit"]],
  ["RSI", ["Opening_1_order_on_indicators", "Oversold_zone", "Overbought_zone",
    "RSI_Period", "Timeframe_indicator"]],
  ["Horário", ["StartHour", "EndHour"]],
];

export default function Settings() {
  const qc = useQueryClient();
  const { data } = useQuery({ queryKey: ["config"], queryFn: api.config });
  const [draft, setDraft] = useState<Record<string, unknown>>({});
  const [note, setNote] = useState("");
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    if (data) setDraft(data.params);
  }, [data]);

  const mut = useMutation({
    mutationFn: () => api.saveConfig(draft, note || undefined),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["config"] });
      setSaved(true);
      setTimeout(() => setSaved(false), 3000);
    },
  });

  if (!data) return <div className="text-term-muted">Carregando…</div>;

  const set = (k: string, v: unknown) => setDraft((d) => ({ ...d, [k]: v }));

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-3">
        <Badge ok={null}>versão {data.version}</Badge>
        <input
          value={note}
          onChange={(e) => setNote(e.target.value)}
          placeholder="nota da alteração (auditoria)"
          className="bg-term-bg border border-term-border rounded px-2 py-1 text-xs flex-1 max-w-md"
        />
        <button
          onClick={() => mut.mutate()}
          disabled={mut.isPending}
          className="bg-term-cyan/20 text-term-cyan border border-term-cyan/40 rounded px-4 py-1 text-xs hover:bg-term-cyan/30"
        >
          Salvar nova versão
        </button>
        {saved && <span className="text-term-green text-xs">Salvo ✓</span>}
        {mut.isError && <span className="text-term-red text-xs">Erro ao salvar</span>}
      </div>

      {GROUPS.map(([group, keys]) => (
        <Panel key={group} title={group}>
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-3">
            {keys.map((k) => (
              <Field key={k} k={k} v={draft[k]} onChange={set} />
            ))}
          </div>
        </Panel>
      ))}
    </div>
  );
}

function Field({ k, v, onChange }: { k: string; v: unknown; onChange: (k: string, v: unknown) => void }) {
  if (typeof v === "boolean") {
    return (
      <label className="flex items-center justify-between bg-term-bg border border-term-border rounded px-2 py-1.5 text-xs">
        <span className="text-term-muted">{k}</span>
        <input type="checkbox" checked={v} onChange={(e) => onChange(k, e.target.checked)} />
      </label>
    );
  }
  if (k === "trailing_mode") {
    return (
      <label className="flex items-center justify-between bg-term-bg border border-term-border rounded px-2 py-1.5 text-xs">
        <span className="text-term-muted">{k}</span>
        <select
          value={String(v)}
          onChange={(e) => onChange(k, e.target.value)}
          className="bg-term-bg text-gray-200 text-xs"
        >
          <option value="off">off</option>
          <option value="compat">compat</option>
          <option value="corrected">corrected</option>
        </select>
      </label>
    );
  }
  return (
    <label className="flex items-center justify-between bg-term-bg border border-term-border rounded px-2 py-1.5 text-xs">
      <span className="text-term-muted">{k}</span>
      <input
        value={String(v ?? "")}
        onChange={(e) => {
          const raw = e.target.value;
          const n = Number(raw);
          onChange(k, raw !== "" && !Number.isNaN(n) ? n : raw);
        }}
        className="bg-term-bg text-right text-gray-200 text-xs w-28 outline-none"
      />
    </label>
  );
}
