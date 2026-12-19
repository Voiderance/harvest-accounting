import {
  ResponsiveContainer,
  BarChart,
  Bar,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
} from "recharts";
import type { Dashboard } from "../types";
import { reasons } from "../types";
import { num } from "../format";

type Row = { name: string; value: number; raw: string };
function Plot({
  title,
  rows,
  color,
}: {
  title: string;
  rows: Row[];
  color: string;
}) {
  const nonzero = rows.some((x) => x.value > 0);
  return (
    <article className="panel chart-panel">
      <div className="panel-head">

        <h2>{title}</h2>
        <p className="chart-unit">Масса потерь, кг</p>
      </div>
      {nonzero ? (
        <>
          <div className="chart-scroller">
            <div
              style={{
                width: "100%",
                height: Math.max(145, rows.length * 41 + 40),
              }}
            >
              <ResponsiveContainer width="100%" height="100%" minWidth={0}>
                <BarChart
                  data={rows}
                  layout="vertical"
                  margin={{ left: 2, right: 22, top: 6, bottom: 3 }}
                  accessibilityLayer
                >
                  <CartesianGrid
                    stroke="var(--line)"
                    horizontal={false}
                    strokeDasharray="3 4"
                  />
                  <XAxis
                    type="number"
                    domain={[0, "auto"]}
                    tick={{ fontSize: 11, fill: "var(--faint)" }}
                    axisLine={false}
                    tickLine={false}
                    tickFormatter={(v) => num(v)}
                  />
                  <YAxis
                    type="category"
                    dataKey="name"
                    width={100}
                    tick={{ fontSize: 11, fill: "var(--ink)" }}
                    axisLine={false}
                    tickLine={false}
                    interval={0}
                    tickFormatter={(v) =>
                      v.length > 14 ? v.slice(0, 13) + "…" : v
                    }
                  />
                  <Tooltip
                    cursor={{ fill: "var(--leaf)" }}
                    contentStyle={{ background: "var(--surface)", border: "1px solid var(--line)", borderRadius: 10, color: "var(--ink)" }}
                    formatter={(value) => [
                      num(Number(value)) + " кг",
                      "Потери",
                    ]}
                  />
                  <Bar
                    dataKey="value"
                    fill={color}
                    barSize={16}
                    radius={[0, 4, 4, 0]}
                    isAnimationActive={false}
                  />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
          <details className="chart-values">
            <summary>Значения диаграммы</summary>
            <dl>
              {rows.map((r, i) => (
                <div key={i}>
                  <dt>{r.name}</dt>
                  <dd>{num(r.raw)} кг</dd>
                </div>
              ))}
            </dl>
          </details>
        </>
      ) : (
        <div className="chart-empty">
          <span className="empty-bars" aria-hidden="true">
            <i />
            <i />
            <i />
            <i />
          </span>
          <strong>Потерь пока нет</strong>
          <span>Здесь появится масса списаний по выбранным партиям.</span>
        </div>
      )}
    </article>
  );
}
export default function LossCharts({ data }: { data: Dashboard }) {
  return (
    <div className="chart-grid">
      <Plot
        title="По культурам"
        color="var(--forest)"
        rows={data.loss_by_crop.map((x) => ({
          name: x.crop_name,
          value: Number(x.quantity),
          raw: x.quantity,
        }))}
      />
      <Plot
        title="По причинам"
        color="#a97b28"
        rows={data.loss_by_reason.map((x) => ({
          name: reasons[x.reason],
          value: Number(x.quantity),
          raw: x.quantity,
        }))}
      />
    </div>
  );
}
