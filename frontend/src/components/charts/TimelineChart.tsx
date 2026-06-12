"use client";

import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import type { TimelineItem } from "@/lib/api";

type TimelineChartProps = {
  items: TimelineItem[];
};

export function TimelineChart({ items }: TimelineChartProps) {
  if (items.length === 0) {
    return <div className="chartEmpty">Sem histórico temporal ainda</div>;
  }

  const data = items.map((item) => ({
    ...item,
    label: item.mes.slice(5) + "/" + item.mes.slice(2, 4),
  }));

  return (
    <div className="chartWrap chartWrap--tall">
      <ResponsiveContainer width="100%" height={280}>
        <AreaChart data={data} margin={{ top: 8, right: 8, left: -20, bottom: 0 }}>
          <defs>
            <linearGradient id="gradPos" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#34d399" stopOpacity={0.4} />
              <stop offset="100%" stopColor="#34d399" stopOpacity={0} />
            </linearGradient>
            <linearGradient id="gradNeg" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#f87171" stopOpacity={0.4} />
              <stop offset="100%" stopColor="#f87171" stopOpacity={0} />
            </linearGradient>
          </defs>
          <CartesianGrid stroke="rgba(148,163,184,0.08)" vertical={false} />
          <XAxis
            dataKey="label"
            tick={{ fill: "#64748b", fontSize: 11 }}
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
          />
          <Area
            type="monotone"
            dataKey="positivas"
            stackId="1"
            stroke="#34d399"
            fill="url(#gradPos)"
            strokeWidth={2}
          />
          <Area
            type="monotone"
            dataKey="negativas"
            stackId="1"
            stroke="#f87171"
            fill="url(#gradNeg)"
            strokeWidth={2}
          />
          <Area
            type="monotone"
            dataKey="neutras"
            stackId="1"
            stroke="#64748b"
            fill="rgba(100,116,139,0.15)"
            strokeWidth={1}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}
