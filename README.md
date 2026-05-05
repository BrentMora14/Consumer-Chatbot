# 🧴 P&G Consumer Insights Chatbot

> An AI-powered chatbot that lets non-technical brand managers and marketers ask plain-English questions about P&G product sales and consumer reviews — no SQL required.

---

## Business Problem

P&G brand managers need daily answers from sales and consumer data. Today, they either wait for analysts to run reports or struggle with BI dashboards that require technical knowledge. This chatbot removes that bottleneck: a brand manager can type *"Which Olay product has the worst reviews in Asia Pacific?"* and get an answer in seconds, without writing a single line of SQL.

---

## Demo

```
User:   Which brand had the highest revenue last year?
Bot:    Africa & Middle East led all regions with $731K in total revenue,
        closely followed by Asia Pacific at $731K. North America came in
        fourth at $676K, suggesting stronger per-unit pricing in emerging
        markets despite similar volume.

        [▼ View SQL & raw data]
```

---

## Architecture

```
User Question (plain English)
        │
        ▼
┌──────────────────┐
│  Streamlit UI    │   app.py
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│  ChatbotEngine   │   Orchestrates the full pipeline
└────────┬─────────┘
         │
    ┌────┴──────┐
    ▼           ▼
┌────────┐  ┌──────────────────┐
│  DB    │  │  QueryGenerator  │  NL → SQL via Claude API
│Manager │  └────────┬─────────┘
└────┬───┘           │ SQL
     │               ▼
     └──────► Execute on SQLite
                     │ DataFrame
                     ▼
             ┌───────────────────┐
             │ ResponseFormatter │  DataFrame → plain English via Claude
             └───────────────────┘
                     │
                     ▼
              Answer shown in UI
```

**Key design decision:** Two Claude API calls per question — one to generate SQL, one to explain the result. This separation keeps each prompt focused and makes the system easy to debug (you can always inspect the generated SQL).

---

## Tech Stack

| Layer | Technology | Cost |
|---|---|---|
| UI | Streamlit | Free |
| Database | SQLite (Python built-in) | Free |
| LLM | Claude API (`claude-sonnet-4`) | Free tier available |
| Data layer | Pandas | Free |
| Data seeding | Faker | Free |
| Config | python-dotenv | Free |

---

## Project Structure

```
consumer-insights-chatbot/
├── app.py                  # Streamlit entry point
├── seed_data.py            # Run once to create & populate the DB
├── requirements.txt
├── .env.example            # Copy to .env and add your API key
├── .gitignore
├── data/
│   └── insights.db         # SQLite DB (auto-created by seed_data.py)
└── src/
    ├── database.py         # DatabaseManager — schema + query execution
    ├── query_generator.py  # QueryGenerator — NL → SQL via Claude
    ├── response_formatter.py # ResponseFormatter — results → plain English
    └── chatbot.py          # ChatbotEngine — orchestrates the pipeline
```

---

## Setup

### 1. Clone and install dependencies

```bash
git clone https://github.com/your-username/consumer-insights-chatbot
cd consumer-insights-chatbot
pip install -r requirements.txt
```

### 2. Add your Anthropic API key

```bash
cp .env.example .env
```

Edit `.env`:
```
ANTHROPIC_API_KEY=sk-ant-your-key-here
```

Get a free API key at [console.anthropic.com](https://console.anthropic.com).

### 3. Seed the database (run once)

```bash
python seed_data.py
```

This creates `data/insights.db` with:
- **20 products** across 8 P&G brands (Tide, Olay, Gillette, Pampers, etc.)
- **2,000 sales transactions** across 5 global regions (2022–2024)
- **1,000 consumer reviews** with ratings and sentiment labels

### 4. Launch the app

```bash
streamlit run app.py
```

Open [http://localhost:8501](http://localhost:8501) in your browser.

---

## Example Questions

| Question | What it demonstrates |
|---|---|
| *Which region had the highest total revenue?* | Aggregation + sorting |
| *What are the top 5 products by units sold?* | JOIN across tables |
| *Which brand has the best average customer rating?* | Multi-table aggregation |
| *How many negative reviews did Olay receive?* | Filtering by sentiment |
| *Show me total revenue by category.* | GROUP BY |
| *Which products have an average rating below 3?* | HAVING clause |
| *How did Tide sales compare across regions?* | Filtered GROUP BY |
| *Show me monthly revenue trends for 2023.* | Date functions + time series |

---

## How It Works — In Depth

### Step 1: Schema injection
On startup, `DatabaseManager.get_schema()` and `get_sample_values()` extract the live table structure and categorical values (brand names, regions, etc.) and inject them into Claude's system prompt. This means Claude always writes SQL using the correct column names and exact string values.

### Step 2: NL → SQL
`QueryGenerator.generate()` sends the user's question plus the schema to Claude with a strict system prompt: *return only raw SQL, no markdown, no explanation.* The response is cleaned with a regex to strip any accidental code fences.

### Step 3: Execution
`DatabaseManager.execute()` wraps `pd.read_sql_query()` in a try/catch, returning a `(DataFrame, error)` tuple. SQL errors are surfaced to the user with the generated SQL visible, so they can report or debug.

### Step 4: Formatting
`ResponseFormatter.format()` sends the question, SQL, and up to 25 rows of results to a second Claude call with a business-analyst persona. The result is 2–4 sentences of plain English, citing specific numbers.

---

## Skills Demonstrated

- **AI/LLM integration** — prompt engineering, multi-step LLM pipelines, structured outputs
- **Business acumen** — framing a technical tool around a concrete P&G business need
- **Full-stack Python** — Streamlit UI, SQLite, Pandas, REST API client
- **Software design** — clean class separation, error handling, caching, session state
- **Data modeling** — realistic relational schema mirroring CPG analytics databases

---

## Potential Extensions

- [ ] Add a chart view (Plotly) for numeric results
- [ ] Connect to a real P&G-adjacent public dataset (e.g. Nielsen retail data)
- [ ] Add conversation memory so follow-up questions work ("and what about Gillette?")
- [ ] Deploy to Streamlit Community Cloud (free hosting)
- [ ] Add authentication so different brand teams see only their data
