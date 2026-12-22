# Personal Finance Management & Risk Dashboard (FinTrack)

## Project Overview
FinTrack is a full-stack web app where users register, log in, record income and expenses, analyse spending
with charts, and receive an educational financial-risk level with recommendations.

## Problem Statement
Many students and young earners do not track money systematically, so overspending and low savings go
unnoticed. FinTrack turns raw transactions into clear, private insights.

## Objectives
- Demonstrate frontend, backend, database, authentication and data visualisation in one project.
- Implement complete CRUD with per-user data isolation.
- Apply simple, explainable rule-based logic (savings rate, risk, recommendations).

## Features
Register/Login (hashed passwords, sessions) - Dashboard (balance card, 6 summary indicators, savings progress,
cash-flow line chart, spending doughnut) - Add/Edit/Delete income and expenses - Search, type and date filters -
Analysis page with 3 charts + category breakdown - Educational risk assessment - Dynamic recommendations -
Profile update - Optional labelled Demo Data - Friendly error pages - Responsive Bootstrap 5 UI.

## Technology Stack
HTML5, CSS3, JavaScript, Bootstrap 5, Bootstrap Icons, Python, Flask, Jinja2, SQLite (sqlite3), Chart.js,
Flask sessions, Werkzeug password hashing.

## System Architecture
Browser (HTML/CSS/JS + Chart.js) -> Flask routes (`app.py`: validation, business logic, Jinja2 templates)
-> `database.py` (sqlite3 helpers) -> `finance.db`. Charts call `/api/chart-data` (JSON) via `fetch`.

## Database Design
**users**: id (PK, autoincrement), name, email (UNIQUE), password (hash), created_at.
**transactions**: id (PK), user_id (FK -> users.id), type ('income'/'expense'), category, amount (REAL),
date (YYYY-MM-DD), description, created_at. Foreign keys enabled with `PRAGMA foreign_keys = ON`.
Relationship: one user has many transactions.

## CRUD Operations
| Operation | Routes |
|---|---|
| Create | `/register`, `/add-income`, `/add-expense` |
| Read | `/dashboard`, `/transactions`, `/analysis`, `/profile`, `/api/chart-data` |
| Update | `/edit-transaction/<id>`, `/update-profile` |
| Delete | `/delete-transaction/<id>` (POST + confirm dialog) |
Every query includes `user_id = ?`, so changing an ID in the URL never exposes another user's data.

## Financial Calculations
- Balance (Savings) = Total Income - Total Expenses
- Savings % = Balance / Income x 100 (0 when income is 0)
- Expense Ratio = Expenses / Income x 100
- Status: GOOD >= 30%, MODERATE 15-29.99%, HIGH RISK < 15%

## Risk Assessment Logic
- LOW: savings >= 30% and expense ratio <= 70%
- MEDIUM: savings 15% to 29.99%
- HIGH: savings < 15%
Also shown: expense-transaction count and highest spending category. This is an *Educational Financial Risk
Assessment*, not a real banking or credit score.

## Screenshots Placeholder
Add screenshots: Landing page, Dashboard, Transactions, Analysis.

## Installation
Python 3.9+ then `pip install -r requirements.txt`

## How to Run
Locally: `python app.py` and open http://127.0.0.1:5000

**Replit:** create a Python Repl -> upload the files (keep the `templates/` and `static/` folders) -> in Shell run
`pip install -r requirements.txt` -> set Run command to `python app.py` -> click Run. The app listens on
`0.0.0.0` and uses the `PORT` variable (default 5000). The database and tables are created automatically.
No API keys or paid services needed (Bootstrap/Chart.js load from CDN, so internet is required).

## Future Enhancements
Budgets and goals, CSV export, recurring transactions, CSRF tokens, multi-currency.

## Limitations
Rule-based advice only, single currency (INR), no CSRF tokens, SQLite suits small/medium usage.

## Disclaimer
This is an educational financial assessment based on the information entered by the user. It is not
professional financial advice.

## Viva Questions
1. Why Flask, and what does Jinja2 do?
2. How are passwords stored? (Werkzeug hashing)
3. How do sessions keep a user logged in?
4. How do you stop one user seeing another's data? (`WHERE id=? AND user_id=?`)
5. What is SQL injection and how do parameterized queries prevent it?
6. Why use POST for update/delete?
7. Explain the users-transactions relationship and foreign key.
8. How is savings % calculated and divide-by-zero avoided?
9. How does Chart.js get data? (fetch -> `/api/chart-data`)
10. Explain the risk rules and why they are educational only.
11. What does the `@login_required` decorator do?
12. Why `host="0.0.0.0"` on Replit?
13. What is validated on server vs browser?
14. How are monthly totals grouped? (`substr(date,1,7)` + `GROUP BY`)
15. How would you add budgets or CSRF protection?
