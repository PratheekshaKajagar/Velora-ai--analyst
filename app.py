from flask import Flask, render_template, request, jsonify
import pandas as pd
import psycopg2
import json
import re
from datetime import datetime
import os
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = "ai_analyst_secret_2024"

# ✅ Groq client initialized once
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

# ── PostgreSQL Connection ──────────────────────────────────────────────────────

def get_conn():
    return psycopg2.connect(
        host="localhost",
        database="ecommerce_db",
        user="postgres",
        password="Sonu@2004",
        port="5432"
    )

# ── Schema ─────────────────────────────────────────────────────────────────────

def get_schema():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT column_name, data_type
        FROM information_schema.columns
        WHERE table_name = 'customers'
        ORDER BY ordinal_position
    """)
    cols = cur.fetchall()
    cur.close()
    conn.close()
    return ", ".join(f"{c[0]} ({c[1]})" for c in cols)

# ── Run SQL ────────────────────────────────────────────────────────────────────

def run_sql(sql):
    conn = get_conn()
    try:
        df = pd.read_sql_query(sql, conn)
        conn.close()
        return df, None
    except Exception as e:
        conn.close()
        return None, str(e)

# ── Markdown Cleaner ───────────────────────────────────────────────────────────

def clean_markdown(text):
    text = re.sub(r'\*\*(.*?)\*\*', r'\1', text)  # remove **bold**
    text = re.sub(r'\*(.*?)\*', r'\1', text)        # remove *italic*
    return text

# ── NL → SQL ───────────────────────────────────────────────────────────────────

def nl_to_sql(question):
    schema = get_schema()

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{
            "role": "user",
            "content": f"""Convert this question into a valid PostgreSQL query.

Table: customers
Columns: {schema}

Rules:
- Return ONLY the SQL query, nothing else.
- No markdown, no backticks, no explanation.
- Use correct PostgreSQL syntax.
- Boolean column discount_applied stores TRUE/FALSE as boolean.

Question: {question}
SQL:"""
        }]
    )
    sql = response.choices[0].message.content.strip()

    # Cleanup markdown just in case
    sql = re.sub(r"```[\s\S]*?```", "", sql).strip()
    sql = sql.replace("```sql", "").replace("```", "").strip()
    return sql

# ── Insight Generator ──────────────────────────────────────────────────────────

def generate_insight(question, sql, results):
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{
            "role": "user",
            "content": f"""Analyze this data and give 2-3 concise business insights.

Question: {question}
SQL: {sql}
Data: {results}"""
        }]
    )
    return clean_markdown(response.choices[0].message.content.strip())

# ── Save History ───────────────────────────────────────────────────────────────

def save_history(question, sql, result, insight):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS query_history (
            id SERIAL PRIMARY KEY,
            question TEXT,
            sql_query TEXT,
            result_json TEXT,
            insight TEXT,
            created_at TIMESTAMP
        )
    """)
    cur.execute("""
        INSERT INTO query_history (question, sql_query, result_json, insight, created_at)
        VALUES (%s, %s, %s, %s, %s)
    """, (question, sql, result, insight, datetime.now()))
    conn.commit()
    cur.close()
    conn.close()

# ── Dashboard Stats ────────────────────────────────────────────────────────────

def get_dashboard_stats():
    conn = get_conn()
    stats = {}

    stats["total_customers"] = int(
        pd.read_sql("SELECT COUNT(*) AS count FROM customers", conn).iloc[0]["count"]
    )
    stats["avg_spend"] = round(float(
        pd.read_sql("SELECT AVG(total_spend) AS avg FROM customers", conn).iloc[0]["avg"]
    ), 2)
    stats["avg_rating"] = round(float(
        pd.read_sql("SELECT AVG(average_rating) AS avg FROM customers", conn).iloc[0]["avg"]
    ), 2)
    stats["satisfied_pct"] = round(float(
        pd.read_sql("""
            SELECT 100.0 * SUM(CASE WHEN satisfaction_level = 'Satisfied' THEN 1 ELSE 0 END)
                       / COUNT(*) AS pct
            FROM customers
        """, conn).iloc[0]["pct"]
    ), 1)

    stats["membership"] = pd.read_sql(
        "SELECT membership_type, COUNT(*) AS cnt FROM customers GROUP BY membership_type ORDER BY cnt DESC",
        conn
    ).to_dict(orient="records")

    stats["satisfaction"] = pd.read_sql(
        "SELECT satisfaction_level, COUNT(*) AS cnt FROM customers GROUP BY satisfaction_level ORDER BY cnt DESC",
        conn
    ).to_dict(orient="records")

    stats["top_cities"] = pd.read_sql(
        "SELECT city, ROUND(AVG(total_spend)::numeric, 2) AS avg_spend FROM customers GROUP BY city ORDER BY avg_spend DESC LIMIT 5",
        conn
    ).to_dict(orient="records")

    conn.close()
    return stats

# ── Routes ─────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/dashboard")
def dashboard():
    try:
        stats = get_dashboard_stats()
        return render_template("dashboard.html", stats=stats)
    except Exception as e:
        return f"<h2>Dashboard error: {e}</h2><pre>Check your PostgreSQL connection and that the 'customers' table exists.</pre>", 500

@app.route("/query")
def query_page():
    return render_template("query.html")

@app.route("/history")
def history_page():
    try:
        conn = get_conn()
        rows = pd.read_sql("SELECT * FROM query_history ORDER BY id DESC LIMIT 50", conn)
        conn.close()
        return render_template("history.html", history=rows.to_dict(orient="records"))
    except Exception:
        return render_template("history.html", history=[])

# ── API ────────────────────────────────────────────────────────────────────────

@app.route("/api/query", methods=["POST"])
def api_query():
    try:
        data = request.json
        if not data or not data.get("question", "").strip():
            return jsonify({"error": "No question provided"}), 400

        question = data["question"].strip()

        # 1. NL → SQL
        try:
            sql = nl_to_sql(question)
        except Exception as e:
            return jsonify({"error": f"SQL generation failed: {str(e)}"}), 500

        # 2. Execute
        df, err = run_sql(sql)
        if err:
            return jsonify({"error": f"SQL execution error: {err}", "sql": sql}), 400

        rows = df.head(100).to_dict(orient="records")
        columns = list(df.columns)
        total_rows = len(df)

        # 3. Insight
        try:
            insight = generate_insight(question, sql, json.dumps(rows[:10]))
        except Exception as e:
            insight = f"(Insight unavailable: {e})"

        # 4. Save history (non-fatal)
        try:
            save_history(question, sql, json.dumps(rows[:10]), insight)
        except Exception:
            pass

        return jsonify({
            "sql": sql,
            "columns": columns,
            "rows": rows,
            "total_rows": total_rows,
            "insight": insight
        })

    except Exception as e:
        return jsonify({"error": f"Unexpected server error: {str(e)}"}), 500

@app.route("/api/dashboard-stats")
def api_dashboard_stats():
    try:
        return jsonify(get_dashboard_stats())
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ── Entry Point ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    app.run(debug=True)