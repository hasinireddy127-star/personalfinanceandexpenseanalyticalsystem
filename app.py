"""app.py - FinTrack: Personal Finance Management & Risk Dashboard (Flask)."""
import math
import os
import re
import sqlite3
from datetime import datetime, date
from functools import wraps

from flask import (Flask, render_template, request, redirect, url_for,
                   session, flash, jsonify)
from werkzeug.security import generate_password_hash, check_password_hash

from database import get_db, init_db, add_demo_data, remove_demo_data

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "fintrack-college-project-secret-key")

INCOME_SOURCES = ["Salary", "Freelance", "Business", "Scholarship", "Allowance", "Investment", "Other"]
EXPENSE_CATEGORIES = ["Food", "Transportation", "Education", "Shopping", "Bills",
                      "Entertainment", "Healthcare", "Rent", "Travel", "Other"]
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
DISCLAIMER = ("This is an educational financial assessment based on the information entered "
              "by the user. It is not professional financial advice.")


# ---------------------------------------------------------------- helpers
@app.template_filter("inr")
def inr(value):
    """Format a number as Indian Rupees, e.g. 125000 -> ₹1,25,000."""
    value = float(value or 0)
    whole, dec = f"{abs(value):.2f}".split(".")
    if len(whole) > 3:
        head, tail, parts = whole[:-3], whole[-3:], []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        whole = ",".join(parts + [tail])
    return ("-" if value < 0 else "") + "₹" + whole + ("" if dec == "00" else "." + dec)


def login_required(view):
    """Decorator: only logged-in users (whose account still exists) may open a page."""
    @wraps(view)
    def wrapper(*args, **kwargs):
        uid = session.get("user_id")
        if uid:
            db = get_db()
            user = db.execute("SELECT id FROM users WHERE id = ?", (uid,)).fetchone()
            db.close()
            if user:
                return view(*args, **kwargs)
            session.clear()
        flash("Please login to continue.", "warning")
        return redirect(url_for("login"))
    return wrapper


def validate_transaction(form, options):
    """Validate the add/edit form. Returns (clean_data, list_of_errors)."""
    errors = []
    category = form.get("category", "").strip()
    tx_date = form.get("date", "").strip()
    description = form.get("description", "").strip()[:200]
    amount = 0.0
    try:
        amount = float(form.get("amount", "").strip())
        if not math.isfinite(amount) or amount <= 0:
            errors.append("Amount must be greater than 0.")
        elif amount > 1_000_000_000:
            errors.append("Amount is too large.")
    except ValueError:
        errors.append("Please enter a valid amount.")
    if category not in options:
        errors.append("Please select a valid category / source.")
    if not tx_date:
        errors.append("Date is required.")
    else:
        try:
            datetime.strptime(tx_date, "%Y-%m-%d")
        except ValueError:
            errors.append("Please enter a valid date.")
    return {"amount": round(amount, 2), "category": category, "date": tx_date,
            "description": description}, errors


def compute_summary(user_id):
    """All financial calculations for one user (parameterized queries, user-specific)."""
    db = get_db()
    totals = {r["type"]: r for r in db.execute(
        "SELECT type, COALESCE(SUM(amount),0) AS total, COUNT(*) AS cnt "
        "FROM transactions WHERE user_id = ? GROUP BY type", (user_id,)).fetchall()}
    cats = db.execute(
        "SELECT category, SUM(amount) AS total FROM transactions "
        "WHERE user_id = ? AND type = 'expense' GROUP BY category ORDER BY total DESC",
        (user_id,)).fetchall()
    db.close()

    income = totals["income"]["total"] if "income" in totals else 0
    expenses = totals["expense"]["total"] if "expense" in totals else 0
    count = sum(r["cnt"] for r in totals.values())
    expense_count = totals["expense"]["cnt"] if "expense" in totals else 0
    balance = income - expenses
    savings_pct = (balance / income * 100) if income > 0 else 0          # no divide-by-zero
    expense_ratio = (expenses / income * 100) if income > 0 else 0
    category_totals = {c["category"]: c["total"] for c in cats}
    top_category = cats[0]["category"] if cats else None

    # Financial status (savings-rate rules)
    if count == 0:
        status, status_text, status_class = "NO DATA", "Add transactions to see your status", "secondary"
    elif savings_pct >= 30:
        status, status_text, status_class = "GOOD", "Good Financial Health", "success"
    elif savings_pct >= 15:
        status, status_text, status_class = "MODERATE", "Moderate Financial Health", "warning"
    else:
        status, status_text, status_class = "HIGH RISK", "High Financial Risk", "danger"

    # Educational risk assessment
    if count == 0:
        risk, risk_class = "NOT ENOUGH DATA", "secondary"
    elif savings_pct >= 30 and expense_ratio <= 70:
        risk, risk_class = "LOW FINANCIAL RISK", "success"
    elif savings_pct >= 15:
        risk, risk_class = "MEDIUM FINANCIAL RISK", "warning"
    else:
        risk, risk_class = "HIGH FINANCIAL RISK", "danger"

    palette = ["#1f5c4a", "#d9a441", "#3b82a0", "#c2593b", "#8a6fb0", "#5aa07a", "#e08a5b", "#7c8b96", "#b5527a", "#4f6d3a"]
    category_list = [{"name": c["category"], "total": c["total"],
                      "pct": round(c["total"] / expenses * 100, 1) if expenses else 0,
                      "color": palette[i % len(palette)]} for i, c in enumerate(cats)]
    s = {"categories": category_list, "income": income, "expenses": expenses, "balance": balance, "savings_pct": round(savings_pct, 1),
         "expense_ratio": round(expense_ratio, 1), "count": count, "expense_count": expense_count,
         "top_category": top_category, "top_amount": cats[0]["total"] if cats else 0,
         "category_totals": category_totals, "status": status, "status_text": status_text,
         "status_class": status_class, "risk": risk, "risk_class": risk_class}
    s["recommendations"] = make_recommendations(s)
    return s


def make_recommendations(s):
    """Rule-based recommendations generated from the user's real data."""
    recs = []
    if s["income"] == 0:
        recs.append("Add your income information to receive a more accurate financial analysis.")
        return recs
    if s["expense_ratio"] > 70:
        recs.append("Your expenses are relatively high compared with your income. "
                    "Consider reviewing unnecessary spending.")
    if s["savings_pct"] < 15:
        recs.append("Try to increase your monthly savings gradually.")
    elif s["savings_pct"] < 30:
        recs.append("Your savings are moderate. Aim for a savings rate of 30% or more.")
    else:
        recs.append("Your current savings rate is healthy. Continue maintaining disciplined spending.")
    if s["top_category"] == "Food":
        recs.append("Food is your highest spending category. Review food-related expenses "
                    "and identify possible savings.")
    elif s["top_category"] and s["top_category"] != "Rent":
        recs.append(f"{s['top_category']} is your highest spending category. Check whether it can be reduced.")
    shopping = s["category_totals"].get("Shopping", 0)
    if s["expenses"] > 0 and shopping / s["expenses"] >= 0.2:
        recs.append("Consider setting a monthly shopping budget.")
    if s["expense_count"] == 0:
        recs.append("You have not recorded any expenses yet. Add them for a complete picture.")
    return recs


# ---------------------------------------------------------------- public pages
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")
        errors = []
        if not name:
            errors.append("Name cannot be empty.")
        if not EMAIL_RE.match(email):
            errors.append("Please enter a valid email address.")
        if len(password) < 6:
            errors.append("Password must be at least 6 characters.")
        if password != confirm:
            errors.append("Password and confirm password must match.")
        if not errors:
            db = get_db()
            try:
                db.execute("INSERT INTO users (name, email, password) VALUES (?,?,?)",
                           (name[:80], email, generate_password_hash(password)))
                db.commit()
                flash("Account created successfully. Please login.", "success")
                return redirect(url_for("login"))
            except sqlite3.IntegrityError:
                errors.append("This email is already registered. Please login instead.")
            finally:
                db.close()
        for e in errors:
            flash(e, "danger")
        return render_template("register.html", form=request.form)
    return render_template("register.html", form={})


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        db = get_db()
        user = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        db.close()
        if user and check_password_hash(user["password"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            return redirect(url_for("dashboard"))
        flash("Invalid email or password.", "danger")
        return render_template("login.html", form=request.form)
    return render_template("login.html", form={})


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("index"))


# ---------------------------------------------------------------- dashboard
@app.route("/dashboard")
@login_required
def dashboard():
    uid = session["user_id"]
    db = get_db()
    recent = db.execute("SELECT * FROM transactions WHERE user_id = ? ORDER BY date DESC, id DESC LIMIT 5",
                        (uid,)).fetchall()
    demo = db.execute("SELECT COUNT(*) FROM transactions WHERE user_id = ? AND description LIKE '[Demo Data]%'",
                      (uid,)).fetchone()[0]
    db.close()
    return render_template("dashboard.html", s=compute_summary(uid), recent=recent,
                           demo_count=demo, disclaimer=DISCLAIMER)


@app.route("/load-demo-data", methods=["POST"])
@login_required
def load_demo_data():
    add_demo_data(session["user_id"])
    flash("Demo Data added. You can remove it anytime from the dashboard.", "info")
    return redirect(url_for("dashboard"))


@app.route("/remove-demo-data", methods=["POST"])
@login_required
def remove_demo():
    remove_demo_data(session["user_id"])
    flash("Demo Data removed.", "info")
    return redirect(url_for("dashboard"))


# ---------------------------------------------------------------- add income / expense
def handle_add(kind, options, template):
    """Shared logic for the Add Income and Add Expense pages."""
    if request.method == "POST":
        data, errors = validate_transaction(request.form, options)
        if errors:
            for e in errors:
                flash(e, "danger")
            return render_template(template, options=options, form=request.form, today=date.today().isoformat())
        db = get_db()
        db.execute("INSERT INTO transactions (user_id, type, category, amount, date, description) "
                   "VALUES (?,?,?,?,?,?)",
                   (session["user_id"], kind, data["category"], data["amount"], data["date"], data["description"]))
        db.commit()
        db.close()
        flash(f"{kind.capitalize()} added successfully.", "success")
        return redirect(url_for("dashboard"))
    return render_template(template, options=options, form={}, today=date.today().isoformat())


@app.route("/add-income", methods=["GET", "POST"])
@login_required
def add_income():
    return handle_add("income", INCOME_SOURCES, "add_income.html")


@app.route("/add-expense", methods=["GET", "POST"])
@login_required
def add_expense():
    return handle_add("expense", EXPENSE_CATEGORIES, "add_expense.html")


# ---------------------------------------------------------------- transactions
@app.route("/transactions")
@login_required
def transactions():
    q = request.args.get("q", "").strip()
    ttype = request.args.get("type", "all")
    tdate = request.args.get("date", "").strip()
    sql, params = "SELECT * FROM transactions WHERE user_id = ?", [session["user_id"]]
    if q:
        sql += " AND (category LIKE ? OR description LIKE ?)"
        params += [f"%{q}%", f"%{q}%"]
    if ttype in ("income", "expense"):
        sql += " AND type = ?"
        params.append(ttype)
    if tdate:
        sql += " AND date = ?"
        params.append(tdate)
    sql += " ORDER BY date DESC, id DESC"
    db = get_db()
    rows = db.execute(sql, params).fetchall()
    db.close()
    return render_template("transactions.html", rows=rows, q=q, ttype=ttype, tdate=tdate)


def get_own_transaction(tx_id):
    """Fetch a transaction ONLY if it belongs to the logged-in user (else None)."""
    db = get_db()
    row = db.execute("SELECT * FROM transactions WHERE id = ? AND user_id = ?",
                     (tx_id, session["user_id"])).fetchone()
    db.close()
    return row


@app.route("/edit-transaction/<int:tx_id>", methods=["GET", "POST"])
@login_required
def edit_transaction(tx_id):
    tx = get_own_transaction(tx_id)
    if tx is None:
        return render_template("error.html", code=404,
                               message="Transaction not found or you do not have access to it."), 404
    options = INCOME_SOURCES if tx["type"] == "income" else EXPENSE_CATEGORIES
    if request.method == "POST":
        data, errors = validate_transaction(request.form, options)
        if errors:
            for e in errors:
                flash(e, "danger")
            return render_template("edit_transaction.html", tx=tx, options=options, form=request.form)
        db = get_db()
        db.execute("UPDATE transactions SET category=?, amount=?, date=?, description=? "
                   "WHERE id=? AND user_id=?",
                   (data["category"], data["amount"], data["date"], data["description"], tx_id, session["user_id"]))
        db.commit()
        db.close()
        flash("Transaction updated successfully.", "success")
        return redirect(url_for("transactions"))
    form = {"amount": tx["amount"], "category": tx["category"], "date": tx["date"],
            "description": tx["description"] or ""}
    return render_template("edit_transaction.html", tx=tx, options=options, form=form)


@app.route("/delete-transaction/<int:tx_id>", methods=["POST"])
@login_required
def delete_transaction(tx_id):
    if get_own_transaction(tx_id) is None:
        return render_template("error.html", code=404,
                               message="Transaction not found or you do not have access to it."), 404
    db = get_db()
    db.execute("DELETE FROM transactions WHERE id = ? AND user_id = ?", (tx_id, session["user_id"]))
    db.commit()
    db.close()
    flash("Transaction deleted successfully.", "success")
    return redirect(url_for("transactions"))


# ---------------------------------------------------------------- analysis + chart API
@app.route("/analysis")
@login_required
def analysis():
    return render_template("analysis.html", s=compute_summary(session["user_id"]), disclaimer=DISCLAIMER)


@app.route("/api/chart-data")
def chart_data():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401
    uid = session["user_id"]
    s = compute_summary(uid)
    db = get_db()
    rows = db.execute("SELECT substr(date,1,7) AS month, type, SUM(amount) AS total FROM transactions "
                      "WHERE user_id = ? GROUP BY month, type ORDER BY month", (uid,)).fetchall()
    db.close()
    months = sorted({r["month"] for r in rows})
    if months:  # fill gaps so the cash-flow line is continuous
        y, m = map(int, months[0].split("-"))
        ey, em = map(int, months[-1].split("-"))
        months = []
        while (y, m) <= (ey, em):
            months.append(f"{y:04d}-{m:02d}")
            y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    inc = {r["month"]: r["total"] for r in rows if r["type"] == "income"}
    exp = {r["month"]: r["total"] for r in rows if r["type"] == "expense"}
    return jsonify({
        "total_income": s["income"], "total_expenses": s["expenses"],
        "category_expenses": s["category_totals"],
        "categories": s["categories"],
        "months": months,
        "monthly_income": [inc.get(m, 0) for m in months],
        "monthly_expenses": [exp.get(m, 0) for m in months],
    })


# ---------------------------------------------------------------- profile
@app.route("/profile")
@login_required
def profile():
    db = get_db()
    user = db.execute("SELECT name, email, created_at FROM users WHERE id = ?", (session["user_id"],)).fetchone()
    db.close()
    return render_template("profile.html", user=user)


@app.route("/update-profile", methods=["POST"])
@login_required
def update_profile():
    name = request.form.get("name", "").strip()
    if not name:
        flash("Name cannot be empty.", "danger")
        return redirect(url_for("profile"))
    db = get_db()
    db.execute("UPDATE users SET name = ? WHERE id = ?", (name[:80], session["user_id"]))  # own id only
    db.commit()
    db.close()
    session["user_name"] = name[:80]
    flash("Profile updated successfully.", "success")
    return redirect(url_for("profile"))


# ---------------------------------------------------------------- friendly errors
@app.errorhandler(404)
def not_found(e):
    return render_template("error.html", code=404, message="The page you are looking for does not exist."), 404


@app.errorhandler(405)
def not_allowed(e):
    return render_template("error.html", code=405, message="This action is not allowed."), 405


@app.errorhandler(sqlite3.Error)
def db_error(e):
    return render_template("error.html", code=500, message="A database problem occurred. Please try again."), 500


@app.errorhandler(500)
def server_error(e):
    return render_template("error.html", code=500, message="Something went wrong. Please try again."), 500


# Create the database and tables on startup (also when run by a server such as gunicorn)
init_db()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
