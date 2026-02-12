from flask import Flask, render_template, request, redirect
import sqlite3
from datetime import date, datetime


app = Flask(__name__)

def init_db():
    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT,
            amount REAL,
            date TEXT
        )
    """)
    conn.commit()
    conn.close()

init_db()


@app.route("/", methods=["GET", "POST"])
def index():
    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    if request.method == "POST":
        category = request.form["category"]
        amount = request.form["amount"]
        date = request.form["date"]

        c.execute(
            "INSERT INTO expenses (category, amount, date) VALUES (?, ?, ?)",
            (category, amount, date),
        )
        conn.commit()
        return redirect("/")

    mode = request.args.get("mode")
    date = request.args.get("date")
    month = request.args.get("month")
    start = request.args.get("start")
    end = request.args.get("end")
    
    
    page = request.args.get("page", 1)
    try:
        page = int(page)
    except:
        page = 1

    limit = 10
    offset = (page - 1) * limit

    query = "SELECT * FROM expenses"
    params = []

    if mode == "daily" and date:
        query += " WHERE date = ?"
        params.append(date)

    elif mode == "monthly" and month:
        query += " WHERE strftime('%Y-%m', date) = ?"
        params.append(month)

    elif mode == "custom" and start and end:
        query += " WHERE date BETWEEN ? AND ?"
        params.extend([start, end])

    query += " ORDER BY date DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])

    
    c.execute(query, params)
    expenses = c.fetchall()

    count_query = "SELECT COUNT(*) FROM expenses"
    count_params = []

    if mode == "daily" and date:
        count_query += " WHERE date = ?"
        count_params.append(date)

    elif mode == "monthly" and month:
        count_query += " WHERE strftime('%Y-%m', date) = ?"
        count_params.append(month)

    elif mode == "custom" and start and end:
        count_query += " WHERE date BETWEEN ? AND ?"
        count_params.extend([start, end])

    c.execute(count_query, count_params)
    total_items = c.fetchone()[0]

    total_pages = (total_items + limit - 1) // limit

    conn.close()
    return render_template(
    "index.html",
    expenses=expenses,
    total_pages=total_pages,
    page=page
)


@app.route("/dashboard")
def dashboard():
    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    mode = request.args.get("mode")
    month = request.args.get("month")

    query = "SELECT category, SUM(amount) FROM expenses"
    params = []

    if mode == "month":
        if not month:
            month = datetime.now().strftime("%Y-%m")
        query += " WHERE strftime('%Y-%m', date) = ?"
        params.append(month)

    query += " GROUP BY category"

    c.execute(query, params)
    data = c.fetchall()
    conn.close()

    categories = [row[0] for row in data]
    totals = [row[1] for row in data]

    return render_template(
        "dashboard.html",
        categories=categories,
        totals=totals,
        selected_month=month,
        mode=mode
    )


@app.route("/report")
def report():
    month = request.args.get("month")

    if not month:
        month = datetime.now().strftime("%Y-%m")

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
        SELECT category, SUM(amount)
        FROM expenses
        WHERE strftime('%Y-%m', date) = ?
        GROUP BY category
    """, (month,))
    data = cursor.fetchall()

    categories = [row[0] for row in data]
    totals = [row[1] for row in data]
    
    cursor.execute("""
        SELECT date, SUM(amount)
        FROM expenses
        WHERE strftime('%Y-%m', date) = ?
        GROUP BY date
        ORDER BY date
    """, (month,))
    daily = cursor.fetchall()

    dates = [row[0] for row in daily]
    daily_totals = [row[1] for row in daily]

    total_month = sum(totals) if totals else 0

    range_months = request.args.get("range", 6)

    try:
        range_months = int(range_months)
    except:
        range_months = 6

    if range_months not in [3, 6, 12]:
        range_months = 6

    cursor.execute("""
    SELECT strftime('%Y-%m', date) as m, SUM(amount)
    FROM expenses
    GROUP BY m
    ORDER BY m DESC
    LIMIT ?
""", (range_months,))

    monthly_data = cursor.fetchall()

    monthly_data.reverse()

    months = [row[0] for row in monthly_data]
    monthly_totals = [row[1] for row in monthly_data]

    conn.close()

    return render_template(
        "report.html",
        categories=categories,
        totals=totals,
        dates=dates,
        daily_totals=daily_totals,
        total_month=total_month,
        selected_month=month,
        months=months,
        monthly_totals=monthly_totals,
        range_months=range_months
    )

@app.route("/clear-all", methods=["POST"])
def clear_all():
    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    c.execute("DELETE FROM expenses")
    conn.commit()
    conn.close()
    return redirect("/")

@app.route("/clear-month", methods=["POST"])
def clear_month():
    month = request.form.get("month")

    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    c.execute(
        "DELETE FROM expenses WHERE strftime('%Y-%m', date)=?",
        (month,)
    )
    conn.commit()
    conn.close()

    return redirect("/")

@app.route("/delete/<int:id>", methods=["POST"])
def delete_item(id):
    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    c.execute("DELETE FROM expenses WHERE id=?", (id,))
    conn.commit()
    conn.close()
    return redirect("/")


if __name__ == "__main__":
    app.run(debug=True)
