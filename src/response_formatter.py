"""
src/response_formatter.py
Turns raw DataFrame query results into plain-English business summaries via Groq (free).
"""

from groq import Groq
import pandas as pd


class ResponseFormatter:
    """
    Uses the Groq API (Llama 3.3 70B) to convert a raw query result (DataFrame)
    into a concise, plain-English answer for a non-technical business user.
    """

    MODEL = "llama-3.3-70b-versatile"

    SYSTEM_PROMPT = """\
You are a senior business analyst at Procter & Gamble summarising data query results \
for brand managers and marketers who are not technical.

Guidelines:
- Write 2-4 sentences maximum. Be concise.
- Lead with the most important insight or number.
- Use business language, not SQL or data science jargon.
- If the result is empty, say so clearly and suggest the user refine their question.
- Round large numbers sensibly (e.g. $1.2M instead of $1,234,567.89).
- Do not repeat the SQL query in your answer.
- Do not use bullet points — write in natural prose.
"""

    def __init__(self, client: Groq) -> None:
        self.client = client

    def format(self, question: str, sql: str, result: pd.DataFrame) -> str:
        """
        Summarise the query result in plain English.
        """
        if result.empty:
            return (
                "The query returned no results. "
                "Try rephrasing your question or checking the filters — "
                "for example, make sure the brand name or region is spelled correctly."
            )

        sample = result.head(25)
        result_text = sample.to_string(index=False)
        row_note = (
            f"(showing first 25 of {len(result)} rows)"
            if len(result) > 25
            else f"({len(result)} rows total)"
        )

        user_message = (
            f"User question: {question}\n\n"
            f"SQL used: {sql}\n\n"
            f"Query result {row_note}:\n{result_text}"
        )

        try:
            response = self.client.chat.completions.create(
                model=self.MODEL,
                max_tokens=300,
                messages=[
                    {"role": "system", "content": self.SYSTEM_PROMPT},
                    {"role": "user", "content": user_message},
                ],
            )
            return response.choices[0].message.content.strip()
        except Exception as exc:
            return f"Here are the results (summary unavailable: {exc}):\n\n{result_text}"
