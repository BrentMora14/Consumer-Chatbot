"""
src/query_generator.py
Converts a plain-English question into a valid SQLite query using Groq (free).
"""

import re

from groq import Groq


class QueryGenerator:
    """
    Uses the Groq API (Llama 3.3 70B) to translate a natural language question
    into a SQLite SELECT statement given the database schema.
    """

    MODEL = "llama-3.3-70b-versatile"

    SYSTEM_PROMPT = """\
You are an expert SQLite query writer for a consumer goods analytics database.

Your job is to convert a plain-English question into a single, valid SQLite SELECT query.

Rules:
- Return ONLY the raw SQL query. No markdown, no explanation, no code fences.
- Always use SELECT statements only — never INSERT, UPDATE, DELETE, or DROP.
- Use table aliases for readability (e.g. p for products, s for sales, r for reviews).
- For date comparisons, use SQLite date functions: DATE(), strftime().
- If the question mentions "last year", interpret relative to the latest date in the sales table.
- If the question is ambiguous, write the most reasonable interpretation.
- Limit results to 50 rows unless the user asks for more.
- Always JOIN using product_id when combining tables.

Database schema:
{schema}

Known categorical values:
{sample_values}
"""

    def __init__(self, client: Groq, schema: str, sample_values: str) -> None:
        self.client = client
        self.system = self.SYSTEM_PROMPT.format(
            schema=schema,
            sample_values=sample_values,
        )

    def generate(self, question: str) -> tuple[str | None, str | None]:
        """
        Call Groq to generate SQL for the given question.

        Returns:
            (sql_string, None)      on success
            (None, error_message)   on failure
        """
        try:
            response = self.client.chat.completions.create(
                model=self.MODEL,
                max_tokens=512,
                messages=[
                    {"role": "system", "content": self.system},
                    {"role": "user", "content": question},
                ],
            )
            raw = response.choices[0].message.content.strip()
            sql = self._clean_sql(raw)
            return sql, None
        except Exception as exc:
            return None, str(exc)

    @staticmethod
    def _clean_sql(raw: str) -> str:
        """Strip markdown code fences if the model wraps the SQL in them."""
        cleaned = re.sub(r"^```(?:sql)?\s*", "", raw, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned)
        return cleaned.strip()
