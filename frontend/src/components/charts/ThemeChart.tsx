"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import type { TemaDistribuicao } from "@/lib/api";

type ThemeChartProps = {
  items: TemaDistribuicao[];
};

export function ThemeChart({ items }: ThemeChartProps) {
  const data = items.slice(0, 8).map((t) => ({
    tema: t.tema.length > 14 ? t.tema.slice(0, 14) + "…" : t.tema,
    count: t.count,
    full: t.tema,
  }));

  if (data.length === 0) {
    return <div className="chartEmpty">Sem temas identificados</div>;
  }

  return (
    <div className="chartWrap chartWrap--tall">
      <ResponsiveContainer width="100%" height={260}>
        <BarChart data={data} layout="vertical" margin={{ top: 4, right: 8, left: 0, bottom: 4 }}>
          <CartesianGrid stroke="rgba(148,163,184,0.08)" horizontal={false} />
          <XAxis type="number" tick={{ fill: "#64748b", fontSize: 11 }} axisLine={false} tickLine={false} />
          <YAxis
            type="category"
            dataKey="tema"
            width={90}
            tick={{ fill: "#94a3b8", fontSize: 11 }}
            axisLine={false}
            tickLine={false}
          />
          <Tooltip
            contentStyle={{
              background: "#141c2e",
              border: "1px solid rgba(148,163,184,0.2)",
              borderRadius: 10,
              color: "#f8fafc",
            }}
            formatter={(value, _name, props) => [
              value,
              (props.payload as { full: string }).full,
            ]}
          />
          <Bar dataKey="count" fill="#6366f1" radius={[0, 6, 6, 0]} maxBarSize={22} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
