import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api, ScannerRow } from "../api";
import { Badge, fmt, Panel, Td, Th } from "../components";

export default function Scanner() {
  const { data } = useQuery({ queryKey: ["scanner"], queryFn: api.scanner });
  const [q, setQ] = useState("");
  const [onlyEligible, setOnlyEligible] = useState(false);
  const [sortKey, setSortKey] = useState<"score" | "symbol">("score");

  let rows = (data ?? []).filter(
    (r) =>
      r.symbol.toLowerCase().includes(q.toLowerCase()) &&
      (!onlyEligible || r.eligible),
  );
  rows = [...rows].sort((a, b) =>
    sortKey === "score" ? parseFloat(b.score) - parseFloat(a.score) : a.symbol.localeCompare(b.symbol),
  );

  return (
    <Panel
      title="Scanner de ativos"
      right={
        <div className="flex gap-2 items-center">
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Buscar…"
            className="bg-term-bg border border-term-border rounded px-2 py-1 text-xs w-36"
          />
          <label className="text-[11px] text-term-muted flex gap-1 items-center">
            <input type="checkbox" checked={onlyEligible} onChange={(e) => setOnlyEligible(e.target.checked)} />
            só elegíveis
          </label>
        </div>
      }
    >
      <div className="overflow-x-auto">
        <table className="w-full text-xs">
          <thead>
            <tr>
              <Th>Ativo</Th>
              <Th>
                <button onClick={() => setSortKey("score")}>Score ↓</button>
              </Th>
              <Th>Elegível</Th>
              <Th>Spread %</Th>
              <Th>Volatilidade %</Th>
              <Th>Volume 24h</Th>
              <Th>Funding</Th>
              <Th>Motivo</Th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r: ScannerRow) => (
              <tr key={r.symbol} className="hover:bg-term-border/30">
                <Td className="font-semibold">{r.symbol}</Td>
                <Td>{fmt(r.score, 1)}</Td>
                <Td>
                  <Badge ok={r.eligible}>{r.eligible ? "SIM" : "NÃO"}</Badge>
                </Td>
                <Td>{fmt(String(r.metrics.spread_pct ?? ""), 4)}</Td>
                <Td>{fmt(String(r.metrics.volatility_pct ?? ""), 2)}</Td>
                <Td>{fmt(String(r.metrics.volume_24h ?? ""), 0)}</Td>
                <Td>{fmt(String(r.metrics.funding_rate ?? ""), 6)}</Td>
                <Td className="text-term-muted max-w-xs truncate">
                  {r.reasons.join(", ") || "—"}
                </Td>
              </tr>
            ))}
            {!rows.length && (
              <tr>
                <Td className="text-term-muted" colSpan={8}>
                  Nenhum resultado — o scanner ainda não rodou.
                </Td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </Panel>
  );
}
