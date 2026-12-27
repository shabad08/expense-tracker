import { useCallback, useEffect, useState } from "react";
import { api } from "./api";
import Charts from "./Charts";

export const money = (n) =>
  new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 0 }).format(n);

const today = () => new Date().toLocaleDateString("en-CA");
const blank = () => ({ date: today(), description: "", amount: "", category: "" });

export default function App({ user, onLogout }) {
  const [month, setMonth] = useState(today().slice(0, 7));
  const [data, setData] = useState(null);
  const [categories, setCategories] = useState([]);
  const [form, setForm] = useState(blank);
  const [message, setMessage] = useState("");

  const load = useCallback(async () => {
    try {
      setData(await api(`/dashboard?month=${month}`));
      setCategories(await api("/categories"));
    } catch (e) {
      setMessage(e.message);
    }
  }, [month]);

  useEffect(() => { load(); }, [load]);

  async function run(action) {
    try {
      await action();
      await load();
    } catch (e) {
      setMessage(e.message);
    }
  }

  function save(e) {
    e.preventDefault();
    run(async () => {
      const { id, ...body } = form;
      const res = await api(id ? `/expenses/${id}` : "/expenses", id ? "PUT" : "POST", body);
      setMessage(res ? `Saved under ${res.category}` : "Changes saved");
      setForm(blank());
    });
  }

  const field = (name) => ({
    value: form[name],
    onChange: (e) => setForm({ ...form, [name]: e.target.value }),
  });

  if (!data) return <main><p>{message || "Loading your expenses…"}</p></main>;

  const spent = Object.fromEntries(data.byCategory.map((c) => [c.category, c.total]));
  const budgetTotal = Object.values(data.budgets).reduce((a, b) => a + b, 0);

  return (
    <main>
      <header>
        <h1>Expense tracker</h1>
        <span>{user} <button onClick={onLogout}>Log out</button></span>
        <input type="month" aria-label="Month" value={month} onChange={(e) => e.target.value && setMonth(e.target.value)} />
      </header>

      <section className="summary">
        <p>Spent this month<strong>{money(data.total)}</strong></p>
        <p>Budget left<strong>{budgetTotal ? money(budgetTotal - data.total) : "Not set"}</strong></p>
        <p>Predicted next month
          <strong>{data.prediction.amount == null ? "–" : money(data.prediction.amount)}</strong>
          <small>{data.prediction.method}</small>
        </p>
      </section>

      <form onSubmit={save}>
        <input type="date" aria-label="Date" required {...field("date")} />
        <input placeholder="What did you buy?" aria-label="Description" required {...field("description")} />
        <input type="number" placeholder="Amount (₹)" aria-label="Amount" min="0.01" step="0.01" required {...field("amount")} />
        <select aria-label="Category" {...field("category")}>
          <option value="">Auto-categorize</option>
          {categories.map((c) => <option key={c}>{c}</option>)}
        </select>
        <button>{form.id ? "Save changes" : "Add expense"}</button>
        {form.id && <button type="button" onClick={() => setForm(blank())}>Cancel</button>}
      </form>
      <p role="status">{message}</p>

      <Charts data={data} />

      <div className="columns">
        <section>
          <h2>Expenses</h2>
          {!data.expenses.length && <p>No expenses this month. Add one above.</p>}
          <ul>
            {data.expenses.map((x) => (
              <li key={x.id}>
                <span>{x.description}<small>{x.date}, {x.category}{x.auto ? " (auto)" : ""}</small></span>
                <b>{money(x.amount)}</b>
                <button onClick={() => setForm({ id: x.id, date: x.date, description: x.description, amount: x.amount, category: x.category })}>Edit</button>
                <button onClick={() => window.confirm("Delete this expense?") && run(() => api(`/expenses/${x.id}`, "DELETE"))}>Delete</button>
              </li>
            ))}
          </ul>
        </section>

        <section>
          <h2>Monthly budgets</h2>
          {categories.map((c) => {
            const limit = data.budgets[c] || 0;
            const used = spent[c] || 0;
            return (
              <label key={c} className={limit && used > limit ? "over" : ""}>
                <span>{c}<small>{money(used)} spent{limit && used > limit ? ", over budget" : ""}</small></span>
                <input
                  key={limit} type="number" min="0" placeholder="Limit" defaultValue={limit || ""}
                  onBlur={(e) => Number(e.target.value) !== limit &&
                    run(() => api(`/budgets/${c}`, "PUT", { amount: e.target.value || 0 }))}
                />
                <progress max={limit || 1} value={limit ? Math.min(used, limit) : 0} />
              </label>
            );
          })}
        </section>
      </div>
    </main>
  );
}
