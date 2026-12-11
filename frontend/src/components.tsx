import { ReactNode } from "react";

export function fmt(v: string | number | null | undefined, digits = 4): string {
  if (v === null || v === undefined) return "—";
  const n = typeof v === "string" ? parseFloat(v) : v;
  if (Number.isNaN(n)) return "—";
  return n.toLocaleString("pt-BR", {
    minimumFractionDigits: 2,
    maximumFractionDigits: digits,
  });
}

export function Money({ v, digits = 4 }: { v: string | null | undefined; digits?: number }) {
  const n = v ? parseFloat(v) : 0;
  const cls = n > 0 ? "text-term-green" : n < 0 ? "text-term-red" : "text-gray-300";
  return <span className={cls}>{fmt(v, digits)}</span>;
}

export function StatCard({ label, value, hint }: { label: string; value: ReactNode; hint?: string }) {
  return (
    <div className="bg-term-panel border border-term-border rounded p-3">
      <div className="text-[11px] uppercase tracking-wide text-term-muted">{label}</div>
      <div className="text-lg mt-1">{value}</div>
      {hint && <div className="text-[11px] text-term-muted mt-0.5">{hint}</div>}
    </div>
  );
}

export function Panel({ title, children, right }: { title: string; children: ReactNode; right?: ReactNode }) {
  return (
    <div className="bg-term-panel border border-term-border rounded">
      <div className="flex items-center justify-between px-3 py-2 border-b border-term-border">
        <h2 className="text-xs uppercase tracking-wide text-term-muted">{title}</h2>
        {right}
      </div>
      <div className="p-3">{children}</div>
    </div>
  );
}

export function Badge({ ok, children }: { ok: boolean | null; children: ReactNode }) {
  const cls =
    ok === null
      ? "bg-term-border text-gray-300"
      : ok
        ? "bg-term-green/15 text-term-green"
        : "bg-term-red/15 text-term-red";
  return <span className={`px-2 py-0.5 rounded text-[11px] ${cls}`}>{children}</span>;
}

export function Th({ children }: { children: ReactNode }) {
  return <th className="text-left text-[11px] uppercase text-term-muted font-normal px-2 py-1.5">{children}</th>;
}

export function Td({ children, className = "", colSpan }: { children: ReactNode; className?: string; colSpan?: number }) {
  return <td colSpan={colSpan} className={`px-2 py-1.5 border-t border-term-border/60 ${className}`}>{children}</td>;
}
