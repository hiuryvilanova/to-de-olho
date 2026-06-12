"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import type { V3ComparacaoItem } from "@/lib/api";

type ComparisonChartProps = {
  items: V3ComparacaoItem[];
};

export function ComparisonChart({ items }: ComparisonChartProps) {
  const data = items.map((item) => ({
    nome: item.nome.split(" ")[0],
    full: item.nome,
    Positivas: item.positivas,
    Negativas: item.negativas,
    Pontuação: item.score_ierp,
  }));

  if (data.length === 0) {
    return <div className="chartEmpty">Selecione pessoas para comparar</div>;
  }

  return (
    <div className="chartWrap chartWrap--tall">
      <ResponsiveContainer width="100%" height={300}>
        <BarChart data={data} margin={{ top: 8, right: 8, left: -16, bottom: 0 }}>
          <CartesianGrid stroke="rgba(148,163,184,0.08)" vertical={false} />
          <XAxis
            dataKey="nome"
            tick={{ fill: "#94a3b8", fontSize: 11 }}
            axisLine={false}
            tickLine={false}
          />
          <YAxis tick={{ fill: "#64748b", fontSize: 11 }} axisLine={false} tickLine={false} />
          <Tooltip
            contentStyle={{
              background: "#141c2e",
              border: "1px solid rgba(148,163,184,0.2)",
              borderRadius: 10,
              color: "#f8fafc",
            }}
            labelFormatter={(_label, payload) =>
              payload?.[0]?.payload?.full ?? _label
            }
          />
          <Legend wrapperStyle={{ fontSize: 12, color: "#94a3b8" }} />
          <Bar dataKey="Positivas" fill="#34d399" radius={[4, 4, 0, 0]} maxBarSize={36} />
          <Bar dataKey="Negativas" fill="#f87171" radius={[4, 4, 0, 0]} maxBarSize={36} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
