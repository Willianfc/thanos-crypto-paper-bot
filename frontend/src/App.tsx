import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "./api";
import Dashboard from "./views/Dashboard";
import Scanner from "./views/Scanner";
import Operations from "./views/Operations";
import Performance from "./views/Performance";
import Settings from "./views/Settings";
import Logs from "./views/Logs";

const TABS = [
  { id: "dashboard", label: "Geral" },
  { id: "scanner", label: "Scanner" },
  { id: "operations", label: "Operações" },
  { id: "performance", label: "Desempenho" },
  { id: "settings", label: "Configurações" },
  { id: "logs", label: "Logs" },
] as const;

type TabId = (typeof TABS)[number]["id"];

export default function App() {
  const [tab, setTab] = useState<TabId>("dashboard");
  const qc = useQueryClient();
  const { data: ov } = useQuery({ queryKey: ["overview"], queryFn: api.overview });
  const ctrl = useMutation({
    mutationFn: (a: "start" | "pause" | "stop") => api.control(a),
    onSuccess: () => qc.invalidateQueries(),
  });

  return (
    <div className="min-h-screen flex flex-col">
      <header className="flex items-center justify-between px-4 py-2 border-b border-term-border bg-term-panel">
        <div className="flex items-center gap-3">
          <span className="text-term-amber font-bold tracking-widest">THANOS</span>
          <span className="text-term-muted text-xs">CRYPTO · paper trading · gate.io futures</span>
        </div>
        <div className="flex items-center gap-2">
          {ov && (
            <span className="text-[11px] text-term-muted mr-2">
              equity ${parseFloat(ov.equity).toFixed(2)}
            </span>
          )}
          <button onClick={() => ctrl.mutate("start")} className="px-3 py-1 text-xs rounded border border-term-green/40 text-term-green hover:bg-term-green/10">▶ start</button>
          <button onClick={() => ctrl.mutate("pause")} className="px-3 py-1 text-xs rounded border border-term-amber/40 text-term-amber hover:bg-term-amber/10">⏸ pause</button>
          <button onClick={() => ctrl.mutate("stop")} className="px-3 py-1 text-xs rounded border border-term-red/40 text-term-red hover:bg-term-red/10">■ stop</button>
        </div>
      </header>

      <nav className="flex gap-1 px-4 py-2 border-b border-term-border bg-term-panel/50">
        {TABS.map((t) => (
          <button
            key={t.id}
            onClick={() => setTab(t.id)}
            className={`px-3 py-1.5 rounded text-xs ${
              tab === t.id
                ? "bg-term-cyan/15 text-term-cyan border border-term-cyan/30"
                : "text-term-muted hover:text-gray-300"
            }`}
          >
            {t.label}
          </button>
        ))}
      </nav>

      <main className="flex-1 p-4 max-w-[1600px] w-full mx-auto">
        {tab === "dashboard" && <Dashboard />}
        {tab === "scanner" && <Scanner />}
        {tab === "operations" && <Operations />}
        {tab === "performance" && <Performance />}
        {tab === "settings" && <Settings />}
        {tab === "logs" && <Logs />}
      </main>
    </div>
  );
}
