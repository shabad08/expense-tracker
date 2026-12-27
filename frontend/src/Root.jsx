import { useEffect, useState } from "react";
import { api } from "./api";
import App from "./App";

export default function Root() {
  const [user, setUser] = useState(undefined);
  const [isNew, setIsNew] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    const out = () => setUser(null);
    window.addEventListener("logged-out", out);
    api("/me").then((d) => setUser(d.user)).catch((e) => { setError(e.message); setUser(null); });
    return () => window.removeEventListener("logged-out", out);
  }, []);

  async function submit(e) {
    e.preventDefault();
    const values = Object.fromEntries(new FormData(e.target));
    try {
      const res = await api(isNew ? "/register" : "/login", "POST", values);
      setError("");
      setUser(res.user);
    } catch (err) {
      setError(err.message);
    }
  }

  async function logout() {
    try {
      await api("/logout", "POST");
      setUser(null);
    } catch (err) {
      window.alert(err.message);
    }
  }

  if (user === undefined) return <main>Loading…</main>;
  if (user) return <App key={user} user={user} onLogout={logout} />;

  return (
    <main className="auth">
      <h1>{isNew ? "Create your account" : "Log in"}</h1>
      <form onSubmit={submit}>
        <input name="username" placeholder="Username" aria-label="Username" autoComplete="username" minLength="3" maxLength="30" required />
        <input name="password" type="password" placeholder="Password" aria-label="Password" autoComplete={isNew ? "new-password" : "current-password"} minLength="8" maxLength="128" required />
        <button>{isNew ? "Create account" : "Log in"}</button>
      </form>
      <p role="alert">{error}</p>
      <button onClick={() => { setIsNew(!isNew); setError(""); }}>
        {isNew ? "I already have an account" : "Create a new account"}
      </button>
    </main>
  );
}
