"""
src/chatbot.py
Orchestrator — wires DatabaseManager, QueryGenerator, and ResponseFormatter
into a single ask() call.
"""

from groq import Groq

from src.database import DatabaseManager
from src.query_generator import QueryGenerator
from src.response_formatter import ResponseFormatter


class ChatbotEngine:
    """
    High-level interface for the consumer insights chatbot.
    Instantiate once per Streamlit session (cache with st.cache_resource).
    """

    SUGGESTED_QUESTIONS = [
        "Which region had the highest total revenue?",
        "What are the top 5 products by units sold?",
        "Which brand has the best average customer rating?",
        "How many negative reviews did Olay receive?",
        "Show me total revenue by category.",
        "What is the best-selling product in Asia Pacific?",
        "Which products have an average rating below 3?",
        "How did Tide sales compare across regions?",
        "What percentage of reviews are positive?",
        "Show me monthly revenue trends for 2023.",
    ]

    def __init__(self, db_path: str, api_key: str) -> None:
        self.db = DatabaseManager(db_path)
        client = Groq(api_key=api_key)
        schema = self.db.get_schema()
        sample_values = self.db.get_sample_values()
        self.query_gen = QueryGenerator(client, schema, sample_values)
        self.formatter = ResponseFormatter(client)

    def ask(self, question: str) -> dict:
        """
        Run the full NL → SQL → Answer pipeline.

        Returns a dict with keys:
            "answer"  : str             — plain-English response
            "sql"     : str | None      — the SQL that was generated
            "result"  : DataFrame | None — raw query result
            "error"   : str | None      — error message if something failed
        """
        # Step 1: Generate SQL
        sql, gen_error = self.query_gen.generate(question)
        if gen_error or not sql:
            return {
                "answer": f"Sorry, I couldn't generate a query for that question. ({gen_error})",
                "sql": None,
                "result": None,
                "error": gen_error,
            }

        # Step 2: Execute SQL
        result, exec_error = self.db.execute(sql)
        if exec_error:
            return {
                "answer": (
                    f"The query I generated returned an error. "
                    f"Try rephrasing your question.\n\nGenerated SQL:\n```sql\n{sql}\n```\n\nError: {exec_error}"
                ),
                "sql": sql,
                "result": None,
                "error": exec_error,
            }

        # Step 3: Format result
        answer = self.formatter.format(question, sql, result)

        return {
            "answer": answer,
            "sql": sql,
            "result": result,
            "error": None,
        }

    def get_suggested_questions(self) -> list[str]:
        return self.SUGGESTED_QUESTIONS

    def close(self) -> None:
        self.db.close()
