import os
import json
import re
from typing import Any, Dict, List

from dotenv import load_dotenv
import google.generativeai as genai

# Load environment variables
load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

# Configure Gemini
genai.configure(api_key=GEMINI_API_KEY)

# Use Gemini model
model = genai.GenerativeModel("gemini-1.5-flash")


def _ensure_api_key():
    if not GEMINI_API_KEY:
        raise ValueError(
            "Gemini API key not found. Set GEMINI_API_KEY in your .env file."
        )


def get_ai_answer(question: str) -> str:
    _ensure_api_key()

    system_prompt = (
        "You are a friendly tutor. Explain answers clearly for students."
    )

    try:
        response = model.generate_content(
            f"{system_prompt}\n\nStudent Question:\n{question}"
        )

        return response.text.strip()

    except Exception as e:
        return f"AI Error: {e}"


def generate_quiz_from_text(notes_text: str) -> List[Dict[str, Any]]:
    _ensure_api_key()

    prompt = f"""
Create 5 multiple choice questions from the following text.

Return strictly in JSON format like this:

{{
 "questions":[
   {{
     "question":"...",
     "options":["A","B","C","D"],
     "answer":"A"
   }}
 ]
}}

Text:
{notes_text}
"""

    try:
        response = model.generate_content(prompt)

        raw = response.text.strip()

        try:
            parsed = json.loads(raw)
        except Exception:
            match = re.search(r"\{.*\}", raw, re.DOTALL)
            parsed = json.loads(match.group(0)) if match else None

        if parsed and "questions" in parsed:
            return parsed["questions"]

        return [{"question": raw, "options": [], "answer": ""}]

    except Exception as e:
        return [{"question": f"Quiz error: {e}", "options": [], "answer": ""}]


def summarize_text(text: str) -> str:
    _ensure_api_key()

    prompt = f"""
Summarize the following text into clear bullet points for students.

Text:
{text}
"""

    try:
        response = model.generate_content(prompt)
        return response.text.strip()

    except Exception as e:
        return f"Summary error: {e}"