import os
import re
import zipfile
import tempfile
from typing import List, Dict, Optional

from PyPDF2 import PdfReader
from docx import Document
import nltk

# Extensions we can extract text from (for notes and for files inside ZIP)
_EXTRACTABLE_EXTENSIONS = (".pdf", ".doc", ".docx", ".ppt", ".pptx", ".txt")


def _ensure_nltk():
    try:
        nltk.data.find("tokenizers/punkt")
    except LookupError:
        nltk.download("punkt", quiet=True)


def _get_openai_client():
    """Return OpenAI client if API key is set, else None."""
    try:
        from config import config
        if getattr(config, "GEMINI_API_KEY", "").strip():
            from openai import OpenAI
            return OpenAI(api_key=config.GEMINI_API_KEY)
    except Exception:
        pass
    return None


def extract_text_from_file(path: str) -> str:
    """Extract text from a note file or from all supported files inside a ZIP."""
    if path.lower().endswith(".zip"):
        return _extract_text_from_zip(path)
    if path.lower().endswith(".pdf"):
        reader = PdfReader(path)
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    if path.lower().endswith((".doc", ".docx")):
        doc = Document(path)
        return "\n".join(p.text for p in doc.paragraphs)
    if path.lower().endswith((".ppt", ".pptx")):
        # ppt/pptx: minimal text extraction (python-pptx for .pptx if needed; fallback to raw read)
        try:
            with open(path, "rb") as f:
                raw = f.read().decode("utf-8", errors="ignore")
            return re.sub(r"[^\w\s.,;:!?\-'\"]", " ", raw)
        except OSError:
            return ""
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()
    except OSError:
        return ""


def _extract_text_from_zip(zip_path: str) -> str:
    """Extract text from all supported note files inside a ZIP (PDF, doc, docx, ppt, pptx, txt)."""
    parts: List[str] = []
    if not os.path.isfile(zip_path) or os.path.getsize(zip_path) == 0:
        return ""
    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            names = [n for n in zf.namelist() if not n.endswith("/") and "__MACOSX" not in n]
            for name in names:
                ext = os.path.splitext(name)[1].lower()
                if ext not in _EXTRACTABLE_EXTENSIONS:
                    continue
                try:
                    with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tmp:
                        tmp.write(zf.read(name))
                        tmp_path = tmp.name
                    try:
                        text = extract_text_from_file(tmp_path)
                        if text.strip():
                            parts.append(f"--- {name} ---\n{text.strip()}")
                    finally:
                        try:
                            os.unlink(tmp_path)
                        except OSError:
                            pass
                except Exception:
                    continue
    except Exception:
        # BadZipFile, OSError, or any other error (e.g. file not a zip, corrupted)
        return ""
    return "\n\n".join(parts) if parts else ""


# ----- Summarization (model: NLTK or OpenAI) -----

def summarize_text(text: str, max_sentences: int = 5) -> str:
    """Local NLTK-based summary."""
    _ensure_nltk()
    sentences = nltk.sent_tokenize(text)
    if len(sentences) <= max_sentences:
        return " ".join(sentences)
    words = re.findall(r"\w+", text.lower())
    freq: Dict[str, int] = {}
    for w in words:
        if len(w) <= 3:
            continue
        freq[w] = freq.get(w, 0) + 1
    scores = []
    for s in sentences:
        s_words = re.findall(r"\w+", s.lower())
        score = sum(freq.get(w, 0) for w in s_words)
        scores.append((score, s))
    scores.sort(reverse=True, key=lambda x: x[0])
    top = [s for _, s in scores[:max_sentences]]
    return " ".join(top)


def summarize_text_with_ai(text: str, max_sentences: int = 8) -> str:
    """
    Notes summarization: use OpenAI if configured, else improved NLTK summary.
    """
    client = _get_openai_client()
    if client:
        try:
            chunk = (text[:12000] + "...") if len(text) > 12000 else text
            r = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are a study assistant. Summarize the following notes clearly and concisely for a student. Use bullet points or short paragraphs. Highlight key concepts and definitions."},
                    {"role": "user", "content": chunk},
                ],
                max_tokens=800,
            )
            if r.choices and r.choices[0].message.content:
                return r.choices[0].message.content.strip()
        except Exception:
            pass
    return summarize_text(text, max_sentences=max_sentences)


# ----- Quiz generation (from notes) -----

def generate_quiz(text: str, num_questions: int = 5) -> List[Dict[str, str]]:
    """Local fill-in-the-blank quiz from longer sentences."""
    _ensure_nltk()
    sentences = [s for s in nltk.sent_tokenize(text) if len(s.split()) > 8]
    questions: List[Dict[str, str]] = []
    for s in sentences:
        tokens = re.findall(r"\w+", s)
        if not tokens:
            continue
        keyword = max(tokens, key=len)
        pattern = re.compile(re.escape(keyword), re.IGNORECASE)
        question_text = pattern.sub("____", s, count=1)
        questions.append({"question": question_text, "answer": keyword})
        if len(questions) >= num_questions:
            break
    return questions


def generate_quiz_with_ai(text: str, num_questions: int = 6) -> List[Dict[str, str]]:
    """
    Quiz based on notes: use OpenAI for varied question types if configured, else local.
    """
    client = _get_openai_client()
    if client:
        try:
            chunk = (text[:10000] + "...") if len(text) > 10000 else text
            r = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "Generate a short quiz from the given notes. Return exactly a JSON array of objects, each with keys: \"question\" (string) and \"answer\" (string). Mix fill-in-the-blank and short-answer questions. No markdown, no code block wrapper, only the JSON array."},
                    {"role": "user", "content": f"Notes:\n{chunk}\n\nGenerate {num_questions} questions."},
                ],
                max_tokens=1000,
            )
            if r.choices and r.choices[0].message.content:
                import json
                raw = r.choices[0].message.content.strip()
                if raw.startswith("```"):
                    raw = re.sub(r"^```\w*\n?", "", raw).rstrip("`")
                arr = json.loads(raw)
                out = []
                for item in arr:
                    if isinstance(item, dict) and item.get("question") and item.get("answer"):
                        out.append({"question": str(item["question"]), "answer": str(item["answer"])})
                if out:
                    return out[:num_questions]
        except Exception:
            pass
    return generate_quiz(text, num_questions=num_questions)


# ----- AI suggest answer (feedback for quiz) -----

def suggest_answer_for_quiz(
    question: str,
    user_answer: str,
    correct_answer: str,
    note_context: Optional[str] = None,
) -> Dict[str, str]:
    """
    AI to suggest/feedback on the student's answer. Returns dict with keys:
    correct (bool), message (str), hint (str, optional).
    """
    client = _get_openai_client()
    if client and (user_answer or question):
        try:
            prompt = f"Question: {question}\nCorrect answer: {correct_answer}\nStudent's answer: {user_answer or '(empty)'}\n"
            if note_context:
                prompt += f"Relevant context from notes (first 500 chars): {note_context[:500]}"
            r = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are a study assistant. Evaluate the student's answer. If correct or close (synonym, rephrasing), say it's correct and encourage. If wrong, say so kindly and give a short hint (1-2 sentences) without revealing the full answer. Reply in JSON: {\"correct\": true/false, \"message\": \"...\", \"hint\": \"...\"}."},
                    {"role": "user", "content": prompt},
                ],
                max_tokens=300,
            )
            if r.choices and r.choices[0].message.content:
                import json
                raw = r.choices[0].message.content.strip()
                if raw.startswith("```"):
                    raw = re.sub(r"^```\w*\n?", "", raw).rstrip("`")
                data = json.loads(raw)
                return {
                    "correct": bool(data.get("correct", False)),
                    "message": str(data.get("message", "")),
                    "hint": str(data.get("hint", "")),
                }
        except Exception:
            pass
    # Local fallback: simple match + hint
    u = (user_answer or "").strip().lower()
    c = (correct_answer or "").strip().lower()
    if u == c or u in c or c in u:
        return {"correct": True, "message": "Correct! Well done.", "hint": ""}
    if not u:
        return {"correct": False, "message": "Try writing an answer.", "hint": "Look for the key term in the sentence."}
    return {"correct": False, "message": "Not quite right.", "hint": f"Hint: the answer is related to \"{correct_answer}\"."}


# ----- Virtual study: AI guidance, roadmap, study materials -----

def get_study_guidance(subject: Optional[str], mode: str = "focus") -> str:
    """
    Right guidance for the student during virtual study (focus or break).
    """
    client = _get_openai_client()
    if client and subject:
        try:
            r = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are a study coach. Give 2-3 short, actionable tips for the student. Be encouraging and specific to the subject if possible."},
                    {"role": "user", "content": f"Subject: {subject}. Mode: {mode}. Give {mode} session tips (e.g. for focus: avoid distractions, set one goal; for break: stretch, rest eyes)."},
                ],
                max_tokens=250,
            )
            if r.choices and r.choices[0].message.content:
                return r.choices[0].message.content.strip()
        except Exception:
            pass
    # Static fallback
    if mode == "break":
        return "• Step away from the screen.\n• Stretch or take a short walk.\n• Hydrate and rest your eyes."
    return "• Set one clear goal for this session.\n• Minimize distractions (phone, notifications).\n• Review key points when you finish."


def get_study_roadmap(subject: Optional[str]) -> str:
    """Provide a proper roadmap for the subject (e.g. week-by-week plan)."""
    client = _get_openai_client()
    if client and subject:
        try:
            r = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are a study planner. Create a concise study roadmap: 4-6 steps or phases (e.g. Week 1: Basics, Week 2: Core concepts). Use bullet points or numbered list. Be practical for a student."},
                    {"role": "user", "content": f"Subject: {subject}. Give a study roadmap."},
                ],
                max_tokens=400,
            )
            if r.choices and r.choices[0].message.content:
                return r.choices[0].message.content.strip()
        except Exception:
            pass
    return "• Week 1: Introduction and key definitions\n• Week 2: Core concepts and examples\n• Week 3: Practice problems\n• Week 4: Revision and past papers"


# Curated video suggestions per subject (can be extended via DB later)
DEFAULT_VIDEO_SUGGESTIONS: Dict[str, List[Dict[str, str]]] = {
    "python": [
        {"title": "Python for Beginners", "url": "https://www.youtube.com/results?search_query=python+programming+full+course", "description": "Full Python programming course for beginners"},
        {"title": "Data Structures in Python", "url": "https://www.youtube.com/results?search_query=data+structures+python", "description": "Lists, dicts, and algorithms"},
    ],
    "math": [
        {"title": "Calculus Basics", "url": "https://www.youtube.com/results?search_query=calculus+for+beginners", "description": "Limits, derivatives, integrals"},
        {"title": "Linear Algebra", "url": "https://www.youtube.com/results?search_query=linear+algebra+course", "description": "Vectors, matrices, eigenvalues"},
    ],
    "physics": [
        {"title": "Physics Fundamentals", "url": "https://www.youtube.com/results?search_query=physics+lecture+university", "description": "Mechanics and waves"},
    ],
    "chemistry": [
        {"title": "Organic Chemistry", "url": "https://www.youtube.com/results?search_query=organic+chemistry+lecture", "description": "Reactions and mechanisms"},
    ],
}


def get_suggested_videos(subject: Optional[str], limit: int = 5) -> List[Dict[str, str]]:
    """
    Suggest video lectures for study. Uses AI if available, else curated list or search link.
    """
    client = _get_openai_client()
    if client and subject:
        try:
            r = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are a study advisor. Suggest 3-5 video lecture resources for the given subject. For each suggest: title, a YouTube search URL (e.g. https://www.youtube.com/results?search_query=SUBJECT+topic), and a short description. Reply as JSON array: [{\"title\": \"...\", \"url\": \"...\", \"description\": \"...\"}]."},
                    {"role": "user", "content": f"Subject: {subject}. Suggest video lectures to study."},
                ],
                max_tokens=500,
            )
            if r.choices and r.choices[0].message.content:
                import json
                raw = r.choices[0].message.content.strip()
                if raw.startswith("```"):
                    raw = re.sub(r"^```\w*\n?", "", raw).rstrip("`")
                arr = json.loads(raw)
                out = []
                for item in arr[:limit]:
                    if isinstance(item, dict) and item.get("title"):
                        out.append({
                            "title": str(item.get("title", "")),
                            "url": str(item.get("url", "https://www.youtube.com/results?search_query=" + (subject or "").replace(" ", "+"))),
                            "description": str(item.get("description", "")),
                        })
                if out:
                    return out
        except Exception:
            pass
    # Fallback: match subject key or generic
    if subject:
        key = subject.lower().strip()
        for k, videos in DEFAULT_VIDEO_SUGGESTIONS.items():
            if k in key or key in k:
                return videos[:limit]
        return [{"title": f"Video lectures: {subject}", "url": f"https://www.youtube.com/results?search_query={subject.replace(' ', '+')}+lecture", "description": "Search for video lectures on this topic."}]
    return [{"title": "General study videos", "url": "https://www.youtube.com/results?search_query=study+lectures", "description": "Search for video lectures on your topic."}]


# ----- AI Doubt Solver: instant hint / step-by-step explanation -----

def get_ai_doubt_hint(title: str, body: str, subject: Optional[str] = None) -> Dict[str, object]:
    """
    AI Doubt Solver: student posts a question → AI gives instant hint or explanation.
    Returns dict with: hint (short), explanation (step-by-step), references (list of dicts with title, url).
    """
    client = _get_openai_client()
    if client and (title or body):
        try:
            prompt = f"Question: {title}\n\nDescription: {body[:1500]}"
            if subject:
                prompt += f"\nSubject/Topic: {subject}"
            r = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are a patient tutor. For the student's doubt: (1) Give a short hint (1-2 sentences). (2) Give a step-by-step explanation. (3) Suggest 1-3 reference links (Wikipedia, MDN, official docs, or YouTube search URLs) as JSON array of objects with 'title' and 'url'. Reply in JSON: {\"hint\": \"...\", \"explanation\": \"...\", \"references\": [{\"title\": \"...\", \"url\": \"...\"}]}. No markdown, only valid JSON."},
                    {"role": "user", "content": prompt},
                ],
                max_tokens=800,
            )
            if r.choices and r.choices[0].message.content:
                import json
                raw = r.choices[0].message.content.strip()
                if raw.startswith("```"):
                    raw = re.sub(r"^```\w*\n?", "", raw).rstrip("`")
                data = json.loads(raw)
                return {
                    "hint": str(data.get("hint", "")),
                    "explanation": str(data.get("explanation", "")),
                    "references": data.get("references") if isinstance(data.get("references"), list) else [],
                }
        except Exception:
            pass
    # Fallback: no AI
    return {
        "hint": "Check your course notes or search for: " + (title or body)[:80],
        "explanation": "Enable AI (set GEMINI_API_KEY) for step-by-step explanation.",
        "references": [{"title": "Search", "url": "https://www.google.com/search?q=" + (title or body).replace(" ", "+")[:50]}],
    }


def get_ai_doubt_answer(title: str, body: str, subject: Optional[str] = None) -> str:
    """
    AI answer to solve the doubt: full solution text suitable for posting as an answer.
    """
    client = _get_openai_client()
    if client and (title or body):
        try:
            prompt = f"Question: {title}\n\nDescription: {body[:2000]}"
            if subject:
                prompt += f"\nSubject: {subject}"
            r = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are a tutor. Write a clear, complete answer to solve the student's doubt. Use plain text, step-by-step if needed. Keep it concise but full enough to resolve the doubt. Do not include meta text like 'Hope this helps' at the end."},
                    {"role": "user", "content": prompt},
                ],
                max_tokens=600,
            )
            if r.choices and r.choices[0].message.content:
                return r.choices[0].message.content.strip()
        except Exception:
            pass
    return "Set GEMINI_API_KEY for AI-generated answers. Meanwhile, check your notes or wait for peer answers."
