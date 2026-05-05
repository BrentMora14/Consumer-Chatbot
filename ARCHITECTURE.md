# Consumer Insights Chatbot — Architecture

> An LLM-powered chatbot that lets non-technical P&G stakeholders query product sales and review data using plain English.

---

## Overview

The app converts a natural language question into SQL, runs it against a local SQLite database, and returns a human-readable answer — all inside a Streamlit UI. No BI tool, no SQL knowledge required.

```
User Question (plain English)
        │
        ▼
┌──────────────────┐
│  Streamlit UI    │  ← app.py
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│  ChatbotEngine   │  ← orchestrates the full pipeline
└────────┬─────────┘
         │
    ┌────┴─────┐
    │          │
    ▼          ▼
┌────────┐  ┌──────────────────┐
│  DB    │  │  QueryGenerator  │  ← NL → SQL via Claude API
│Manager │  └────────┬─────────┘
└────┬───┘           │ SQL string
     │               ▼
     │       ┌───────────────┐
     └──────►│ Execute Query │
             └───────┬───────┘
                     │ raw result (DataFrame)
                     ▼
             ┌──────────────────────┐
             │  ResponseFormatter   │  ← result → readable answer via Claude
             └──────────────────────┘
                     │
                     ▼
              Answer shown in UI
```

---

## Tech Stack (100% Free)

| Layer | Technology | Why |
|---|---|---|
| UI | [Streamlit](https://streamlit.io) | Free, Python-native, no frontend code needed |
| Database | SQLite (built into Python) | Zero setup, file-based, no server |
| LLM | Claude API via `anthropic` SDK | Powers NL→SQL and answer formatting |
| Data manipulation | Pandas | DataFrames for query results |
| Data seeding | Faker + manual CSVs | Generates realistic P&G-like data |
| Environment | python-dotenv | Keeps API key out of source code |

---

## Database Schema

Three tables stored in `data/insights.db`:

```sql
-- Products catalog
CREATE TABLE products (
    product_id   INTEGER PRIMARY KEY,
    name         TEXT,
    brand        TEXT,   -- e.g. Tide, Olay, Gillette
    category     TEXT,   -- e.g. Laundry, Skincare, Grooming
    price_usd    REAL
);

-- Sales transactions
CREATE TABLE sales (
    sale_id      INTEGER PRIMARY KEY,
    product_id   INTEGER REFERENCES products(product_id),
    region       TEXT,   -- e.g. North America, Asia Pacific
    sale_date    DATE,
    units_sold   INTEGER,
    revenue_usd  REAL
);

-- Consumer reviews
CREATE TABLE reviews (
    review_id    INTEGER PRIMARY KEY,
    product_id   INTEGER REFERENCES products(product_id),
    rating       INTEGER,  -- 1–5
    review_text  TEXT,
    review_date  DATE,
    sentiment    TEXT      -- positive / neutral / negative (pre-labelled)
);
```

---

## Classes & Responsibilities

### `DatabaseManager` — `src/database.py`

Owns the SQLite connection and all query execution.

```
DatabaseManager
├── __init__(db_path: str)
│     Opens (or creates) the SQLite connection.
│
├── get_schema() -> str
│     Returns a formatted string of all table schemas.
│     Used by QueryGenerator to give Claude context.
│
├── execute(sql: str) -> pd.DataFrame | str
│     Runs a SQL query. Returns a DataFrame on SELECT,
│     row-count string on INSERT/UPDATE, error message on failure.
│
└── close()
      Closes the connection cleanly.
```

---

### `QueryGenerator` — `src/query_generator.py`

Calls the Claude API to convert a plain-English question into a valid SQL query.

```
QueryGenerator
├── __init__(client: anthropic.Anthropic, schema: str)
│     Stores the API client and schema string for use in prompts.
│
├── generate(question: str) -> str
│     Sends the question + schema to Claude.
│     System prompt: "You are a SQL expert. Given this schema,
│     write a SQLite query that answers the question. Return SQL only."
│     Returns the raw SQL string.
│
└── _clean_sql(raw: str) -> str
      Strips markdown fences (```sql ... ```) from Claude's response
      before execution.
```

---

### `ResponseFormatter` — `src/response_formatter.py`

Calls Claude a second time to turn a raw DataFrame result into a plain-English answer a brand manager can read.

```
ResponseFormatter
├── __init__(client: anthropic.Anthropic)
│
└── format(question: str, sql: str, result: pd.DataFrame) -> str
      Sends the original question + SQL used + result rows to Claude.
      System prompt: "You are a business analyst. Summarise this
      query result in 2–3 plain-English sentences for a non-technical
      P&G brand manager. Be specific, cite numbers."
      Returns the formatted answer string.
```

---

### `ChatbotEngine` — `src/chatbot.py`

Orchestrator. Wires together all three components into a single `ask()` call.

```
ChatbotEngine
├── __init__(db_path: str, api_key: str)
│     Instantiates DatabaseManager, QueryGenerator,
│     ResponseFormatter, and the Anthropic client.
│
├── ask(question: str) -> dict
│     Full pipeline:
│       1. QueryGenerator.generate(question)  → sql
│       2. DatabaseManager.execute(sql)        → result df
│       3. ResponseFormatter.format(...)       → answer
│     Returns {"sql": sql, "result": df, "answer": answer}
│
└── get_suggested_questions() -> list[str]
      Returns a hardcoded list of sample questions shown in the UI
      sidebar to help users get started.
```

---

### `app.py` — Streamlit UI

Not a class — Streamlit uses a script model. Responsibilities:

- Renders chat history using `st.chat_message`
- Calls `ChatbotEngine.ask()` on each user input
- Displays the plain-English answer prominently
- Expands SQL and raw table in a collapsible `st.expander`
- Shows suggested questions in the sidebar

---

### `seed_data.py` — Data seeding script

Run once to populate `data/insights.db`.

```
seed_data.py (script, not a class)
├── create_tables(conn)     — runs CREATE TABLE IF NOT EXISTS statements
├── seed_products(conn)     — inserts ~20 realistic P&G products
├── seed_sales(conn)        — inserts ~2,000 randomised sales rows
└── seed_reviews(conn)      — inserts ~1,000 randomised review rows
```

---

## File Structure

```
consumer-insights-chatbot/
├── app.py                  # Streamlit entry point
├── seed_data.py            # Run once to create & populate the DB
├── requirements.txt
├── .env                    # ANTHROPIC_API_KEY=sk-... (never commit)
├── .env.example            # Safe template to commit
├── .gitignore
├── data/
│   └── insights.db         # SQLite file (auto-created by seed_data.py)
└── src/
    ├── __init__.py
    ├── database.py
    ├── query_generator.py
    ├── response_formatter.py
    └── chatbot.py
```

---

## Setup & Run

```bash
# 1. Clone and install
pip install -r requirements.txt

# 2. Add your API key
cp .env.example .env
# Edit .env: ANTHROPIC_API_KEY=your_key_here

# 3. Seed the database (run once)
python seed_data.py

# 4. Launch
streamlit run app.py
```

---

## Example Questions the Chatbot Can Answer

- *Which region had the highest revenue last quarter?*
- *What are the top 3 Tide products by units sold?*
- *How many 1-star reviews did Olay receive this year?*
- *Which brand has the best average rating?*
- *What is the total revenue for skincare products in Asia Pacific?*
- *Show me the 5 worst-reviewed products.*
