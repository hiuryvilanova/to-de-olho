"use client";

import {
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
} from "recharts";

const COLORS = {
  positivo: "#34d399",
  negativo: "#f87171",
  neutro: "#64748b",
  misto: "#818cf8",
};

type SentimentDonutProps = {
  positivas: number;
  negativas: number;
  neutras: number;
  mistas: number;
};

export function SentimentDonut({ positivas, negativas, neutras, mistas }: SentimentDonutProps) {
  const data = [
    { name: "Positivo", value: positivas, key: "positivo" },
    { name: "Negativo", value: negativas, key: "negativo" },
    { name: "Neutro", value: neutras, key: "neutro" },
    { name: "Misto", value: mistas, key: "misto" },
  ].filter((d) => d.value > 0);

  if (data.length === 0) {
    return <div className="chartEmpty">Sem dados de sentimento</div>;
  }

  return (
    <div className="chartWrap">
      <ResponsiveContainer width="100%" height={220}>
        <PieChart>
          <Pie
            data={data}
            cx="50%"
            cy="50%"
            innerRadius={55}
            outerRadius={85}
            paddingAngle={3}
            dataKey="value"
            stroke="none"
          >
            {data.map((entry) => (
              <Cell key={entry.key} fill={COLORS[entry.key as keyof typeof COLORS]} />
            ))}
          </Pie>
          <Tooltip
            contentStyle={{
              background: "#141c2e",
              border: "1px solid rgba(148,163,184,0.2)",
              borderRadius: 10,
              color: "#f8fafc",
            }}
          />
        </PieChart>
      </ResponsiveContainer>
      <div className="chartLegend">
        {data.map((d) => (
          <span key={d.key} className="legendItem">
            <i style={{ background: COLORS[d.key as keyof typeof COLORS] }} />
            {d.name} ({d.value})
          </span>
        ))}
      </div>
    </div>
  );
}
