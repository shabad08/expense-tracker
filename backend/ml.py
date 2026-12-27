"""Expense categorizer and monthly spending predictor."""
import calendar
from datetime import date
from functools import lru_cache

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.pipeline import make_pipeline

SEED = {
    "Food": "swiggy zomato restaurant lunch dinner breakfast cafe coffee tea pizza burger snacks",
    "Groceries": "grocery vegetables fruits milk bread rice atta supermarket bigbasket blinkit dmart",
    "Transport": "uber ola taxi bus train metro petrol diesel fuel parking auto fare flight",
    "Bills": "electricity water bill internet wifi broadband mobile recharge gas cylinder rent",
    "Shopping": "amazon flipkart myntra clothes shoes shirt electronics headphones furniture",
    "Health": "doctor hospital medicine pharmacy clinic dentist lab test gym fitness",
    "Entertainment": "movie netflix spotify prime game concert party cinema tickets subscription",
    "Education": "course books tuition college school fees exam udemy stationery",
    "Other": "gift donation charity miscellaneous repair salon haircut",
}
CATEGORIES = list(SEED)


@lru_cache(maxsize=128)
def train_categorizer(history):
    """history: (description, category) pairs that the user chose or confirmed."""
    texts, labels = [], []
    for category, words in SEED.items():
        for word in words.split():
            texts.append(word)
            labels.append(category)
    for text, category in history:
        texts += [text] * 3  # the user's own labels count for more
        labels += [category] * 3
    model = make_pipeline(
        TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5)),
        LogisticRegression(C=10, max_iter=1000),
    )
    return model.fit(texts, labels)


def categorize(description, history):
    model = train_categorizer(tuple(sorted(history)))
    probs = model.predict_proba([description.lower()])[0]
    best = probs.argmax()
    category = model.classes_[best] if probs[best] >= 0.25 else "Other"
    return str(category), float(probs[best])


def predict_next_month(rows, today=None):
    """Fit a trend on completed months. Months with no records are skipped."""
    today = today or date.today()
    df = pd.DataFrame(rows, columns=["date", "amount"])
    if df.empty:
        return {"amount": None, "method": "Add expenses to get a prediction"}
    df["month"] = pd.to_datetime(df["date"]).dt.to_period("M")
    totals = df.groupby("month")["amount"].sum().sort_index()
    current = pd.Period(today, "M")
    past = totals[totals.index < current]
    if past.empty:
        days = calendar.monthrange(today.year, today.month)[1]
        pace = totals.get(current, 0) / today.day * days
        return {"amount": round(float(pace), 2), "method": "Based on this month's daily pace"}
    if len(past) < 3:
        return {"amount": round(float(past.mean()), 2), "method": "Average of past months"}
    recent = past.tail(12)
    x = [[p.ordinal] for p in recent.index]
    model = LinearRegression().fit(x, recent.values)
    guess = model.predict([[(current + 1).ordinal]])[0]
    return {"amount": round(max(float(guess), 0), 2),
            "method": f"Linear trend over {len(recent)} months"}
