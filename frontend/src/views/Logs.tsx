import { useQuery } from "@tanstack/react-query";
import { api } from "../api";
import { Panel, Td, Th } from "../components";

export default function Logs() {
  const { data } = useQuery({ queryKey: ["logs"], queryFn: api.logs, refetchInterval: 3000 });
  const logs = data?.logs ?? [];
  const risks = data?.risk_events ?? [];

  const color = (lvl: string) =>
    lvl === "ERROR" ? "text-term-red" : lvl === "WARNING" ? "text-term-amber" : "text-gray-300";

  return (
    <div className="space-y-4">
      <Panel title={`Eventos de risco (${risks.length})`}>
        <table className="w-full text-xs">
          <thead>
            <tr><Th>Horário</Th><Th>Tipo</Th><Th>Detalhes</Th></tr>
          </thead>
          <tbody>
            {risks.map((r, i) => (
              <tr key={i}>
                <Td>{new Date(r.ts).toLocaleString("pt-BR")}</Td>
                <Td className="text-term-amber">{r.kind}</Td>
                <Td className="text-term-muted">{JSON.stringify(r.details)}</Td>
              </tr>
            ))}
          </tbody>
        </table>
      </Panel>

      <Panel title={`Logs de execução (${logs.length})`}>
        <div className="max-h-[32rem] overflow-y-auto">
          <table className="w-full text-xs">
            <thead className="sticky top-0 bg-term-panel">
              <tr><Th>Horário</Th><Th>Nível</Th><Th>Fonte</Th><Th>Mensagem</Th></tr>
            </thead>
            <tbody>
              {logs.map((l) => (
                <tr key={l.id}>
                  <Td className="whitespace-nowrap">{new Date(l.ts).toLocaleString("pt-BR")}</Td>
                  <Td className={color(l.level)}>{l.level}</Td>
                  <Td className="text-term-cyan">{l.source}</Td>
                  <Td className="text-gray-300">{l.message}</Td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>
    </div>
  );
}
