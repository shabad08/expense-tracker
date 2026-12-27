import { Bar, BarChart, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { money } from "./App";

const COLORS = ["#1f4e79", "#e09f1f", "#2a8c82", "#b4456b", "#6b5ca5", "#5b8c3a", "#c4622d", "#3d85c6", "#7a7a7a"];

export default function Charts({ data }) {
  return (
    <div className="columns">
      <section>
        <h2>Spending by category</h2>
        <ResponsiveContainer height={260}>
          <PieChart>
            <Pie data={data.byCategory} dataKey="total" nameKey="category" innerRadius={55} outerRadius={95}>
              {data.byCategory.map((c, i) => <Cell key={c.category} fill={COLORS[i % COLORS.length]} />)}
            </Pie>
            <Tooltip formatter={money} />
          </PieChart>
        </ResponsiveContainer>
        <p>
          {data.byCategory.map((c, i) => (
            <small key={c.category} style={{ color: COLORS[i % COLORS.length] }}>
              {c.category}: {money(c.total)}
            </small>
          ))}
        </p>
      </section>
      <section>
        <h2>Monthly trend</h2>
        <ResponsiveContainer height={260}>
          <BarChart data={data.trend}>
            <XAxis dataKey="month" />
            <YAxis />
            <Tooltip formatter={money} />
            <Bar dataKey="total" name="Spent" fill="#1f4e79" />
          </BarChart>
        </ResponsiveContainer>
      </section>
    </div>
  );
}
