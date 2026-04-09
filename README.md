# DataAtelier — AI-Powered Analytics

Natural Language → SQL + AI Insights engine built with Flask, SQLite, and Claude AI.

## Project Structure

```
ai_analyst/
├── app.py                  # Flask app (routes, DB, AI logic)
├── requirements.txt
├── .gitignore
├── data/
│   └── ecommerce.csv       # Dataset (SQLite DB auto-created on first run)
├── templates/
│   ├── base.html           # Shared nav/layout
│   ├── index.html          # Landing page
│   ├── dashboard.html      # KPI charts
│   ├── query.html          # NL → SQL interface
│   └── history.html        # Query log
└── static/
    ├── css/style.css
    └── js/main.js
```

## Setup (PyCharm)

### 1. Create virtual environment
```bash
python -m venv .venv
# Activate (Mac/Linux):  source .venv/bin/activate
# Activate (Windows):    .venv\Scripts\activate
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Set your Anthropic API key

**Mac/Linux** — add to `~/.zshrc` or `~/.bashrc`:
```bash
export ANTHROPIC_API_KEY="sk-ant-..."
```

**Windows** — set as an environment variable in System Settings, or:
```bash
set ANTHROPIC_API_KEY=sk-ant-...
```

In PyCharm you can also add it under:
`Run → Edit Configurations → Environment variables`

### 4. Run
```bash
python app.py
```
Open **http://localhost:5000**

The SQLite database is created automatically from `data/ecommerce.csv` on first run.

## Deploying to Git

```bash
git init
git add .
git commit -m "Initial commit — DataAtelier AI Analyst"
git remote add origin https://github.com/YOUR_USERNAME/data-atelier.git
git push -u origin main
```

> **Note:** `data/*.db` is in `.gitignore`. The CSV is committed so the DB can be rebuilt anywhere.

## Sample Questions to Try

- *Which city has the highest average spend?*
- *How many Gold members are satisfied?*
- *Show top 10 customers by total spend*
- *What is the average rating by membership type?*
- *Compare average spend by gender*
- *How many customers applied a discount?*

## Tech Stack

| Layer | Tech |
|-------|------|
| Frontend | HTML, CSS (custom), Vanilla JS |
| Backend | Python 3.11+, Flask |
| Database | SQLite (via pandas) |
| AI | Anthropic Claude (claude-sonnet-4) |
| Version Control | Git / GitHub |
