import os
from datetime import date, timedelta
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory, session
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_login import (LoginManager, UserMixin, current_user, login_required,
                         login_user, logout_user)
from flask_wtf.csrf import CSRFError, CSRFProtect, generate_csrf
from sqlalchemy.exc import IntegrityError
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.security import check_password_hash, generate_password_hash

import ml
from db import execute, query

PRODUCTION = os.getenv("PRODUCTION") == "1"
DIST = Path(__file__).parent.parent / "frontend" / "dist"

app = Flask(__name__, static_folder=None)
secret = os.getenv("SECRET_KEY")
if PRODUCTION and not secret:
    raise RuntimeError("Set SECRET_KEY before running in production")
app.config.update(
    SECRET_KEY=secret or "local-development-only",
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=PRODUCTION,
    PERMANENT_SESSION_LIFETIME=timedelta(days=7),
    MAX_CONTENT_LENGTH=16 * 1024,
)
if PRODUCTION:  # assumes one reverse proxy from the host, which provides HTTPS
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
CSRFProtect(app)
limiter = Limiter(get_remote_address, app=app, storage_uri="memory://")
login_manager = LoginManager(app)


class User(UserMixin):
    def __init__(self, row):
        self.id, self.username = row["id"], row["username"]


@login_manager.user_loader
def load_user(user_id):
    rows = query("SELECT * FROM users WHERE id = :id", id=int(user_id))
    return User(rows[0]) if rows else None


@login_manager.unauthorized_handler
def unauthorized():
    return jsonify(error="Please log in"), 401


@app.errorhandler(ValueError)
@app.errorhandler(TypeError)
def bad_input(error):
    return jsonify(error=str(error)), 400


@app.errorhandler(CSRFError)
def bad_token(_):
    return jsonify(error="Session expired. Refresh the page."), 400


@app.errorhandler(429)
def too_many(_):
    return jsonify(error="Too many attempts. Wait a minute."), 429


def body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ValueError("Invalid request")
    return data


# ---- accounts ----
@app.get("/api/me")
def me():
    name = current_user.username if current_user.is_authenticated else None
    return jsonify(user=name, csrf=generate_csrf())


def sign_in(row):
    session.clear()
    session.permanent = True
    login_user(User(row))
    return jsonify(user=row["username"])


@app.post("/api/register")
@limiter.limit("5 per minute")
def register():
    data = body()
    name = str(data.get("username", "")).strip().lower()
    password = str(data.get("password", ""))
    if not 3 <= len(name) <= 30 or not 8 <= len(password) <= 128:
        raise ValueError("Username needs 3-30 characters, password 8-128")
    try:
        execute("INSERT INTO users (username, password_hash) VALUES (:n, :p)",
                n=name, p=generate_password_hash(password))
    except IntegrityError:
        raise ValueError("That username is taken")
    return sign_in(query("SELECT * FROM users WHERE username = :n", n=name)[0])


@app.post("/api/login")
@limiter.limit("10 per minute")
def login():
    data = body()
    rows = query("SELECT * FROM users WHERE username = :n",
                 n=str(data.get("username", "")).strip().lower())
    if not rows or not check_password_hash(rows[0]["password_hash"], str(data.get("password", ""))):
        return jsonify(error="Wrong username or password"), 401
    return sign_in(rows[0])


@app.post("/api/logout")
def logout():
    logout_user()
    session.clear()
    return "", 204


# ---- expenses: every query is limited to current_user.id ----
def parse_expense(data):
    description = str(data.get("description", "")).strip()[:200]
    amount = float(data.get("amount", 0))
    day = date.fromisoformat(str(data.get("date", ""))).isoformat()
    if not description or not 0 < amount < 1e12:
        raise ValueError("Enter a description and an amount above 0")
    category, auto = data.get("category"), 0
    if category not in ml.CATEGORIES:
        rows = query("SELECT description, category FROM expenses "
                     "WHERE user_id = :u AND auto = 0", u=current_user.id)
        history = [(r["description"].lower(), r["category"]) for r in rows]
        category, auto = ml.categorize(description, history)[0], 1
    return dict(date=day, description=description, amount=amount, category=category, auto=auto)


@app.get("/api/categories")
@login_required
def categories():
    return jsonify(ml.CATEGORIES)


@app.post("/api/expenses")
@login_required
def add_expense():
    values = parse_expense(body())
    execute("INSERT INTO expenses (user_id, date, description, amount, category, auto) "
            "VALUES (:u, :date, :description, :amount, :category, :auto)",
            u=current_user.id, **values)
    return jsonify(category=values["category"]), 201


@app.route("/api/expenses/<int:item>", methods=["PUT", "DELETE"])
@login_required
def change_expense(item):
    if request.method == "DELETE":
        changed = execute("DELETE FROM expenses WHERE id = :i AND user_id = :u",
                          i=item, u=current_user.id)
    else:
        changed = execute(
            "UPDATE expenses SET date=:date, description=:description, amount=:amount, "
            "category=:category, auto=:auto WHERE id=:i AND user_id=:u",
            i=item, u=current_user.id, **parse_expense(body()))
    return ("", 204) if changed else (jsonify(error="Not found"), 404)


@app.put("/api/budgets/<category>")
@login_required
def set_budget(category):
    amount = float(body().get("amount", 0))
    if category not in ml.CATEGORIES or not 0 <= amount < 1e12:
        raise ValueError("Invalid budget")
    execute("INSERT INTO budgets (user_id, category, amount) VALUES (:u, :c, :a) "
            "ON CONFLICT (user_id, category) DO UPDATE SET amount = excluded.amount",
            u=current_user.id, c=category, a=amount)
    return "", 204


@app.get("/api/dashboard")
@login_required
def dashboard():
    u = current_user.id
    month = request.args.get("month") or date.today().strftime("%Y-%m")
    where = "WHERE user_id = :u AND substr(date,1,7) = :m"
    items = query(f"SELECT * FROM expenses {where} ORDER BY date DESC, id DESC", u=u, m=month)
    by_category = query(f"SELECT category, SUM(amount) AS total FROM expenses {where} "
                        "GROUP BY category ORDER BY total DESC", u=u, m=month)
    trend = query("SELECT substr(date,1,7) AS month, SUM(amount) AS total FROM expenses "
                  "WHERE user_id = :u GROUP BY substr(date,1,7) ORDER BY month DESC LIMIT 12", u=u)[::-1]
    rows = query("SELECT date, amount FROM expenses WHERE user_id = :u", u=u)
    budgets = query("SELECT category, amount FROM budgets WHERE user_id = :u", u=u)
    return jsonify(expenses=items, byCategory=by_category, trend=trend,
                   budgets={b["category"]: b["amount"] for b in budgets},
                   total=sum(i["amount"] for i in items),
                   prediction=ml.predict_next_month([(r["date"], r["amount"]) for r in rows]))


# ---- built React app (production) ----
@app.get("/")
@app.get("/<path:path>")
def frontend(path="index.html"):
    return send_from_directory(DIST, path)


if __name__ == "__main__":
    if PRODUCTION:
        from waitress import serve
        serve(app, host="0.0.0.0", port=int(os.getenv("PORT", "8000")))
    else:
        app.run(port=5000, debug=True)
