import os
import requests
import streamlit as st

from pathlib import Path
from dotenv import load_dotenv
from backend.prompt import create_movie_prompt


# =====================================
# LOAD ENVIRONMENT VARIABLES
# =====================================

BASE_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BASE_DIR / ".env"

load_dotenv(dotenv_path=ENV_PATH)


# =====================================
# OPENROUTER CONFIGURATION
# =====================================

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

MODEL = "openrouter/free"

session = requests.Session()


# =====================================
# CINEMATE AI RECOMMENDATION ENGINE
# =====================================

def get_movie_recommendations(preferences):

    # First try Streamlit Cloud Secrets
    try:
        api_key = st.secrets.get("OPENROUTER_API_KEY", "")
    except Exception:
        api_key = ""

    # Fallback to local .env file
    if not api_key:
        api_key = os.getenv("OPENROUTER_API_KEY", "")

    api_key = api_key.strip()

    if not api_key:
        return "Error: OpenRouter API key not found."

    try:

        prompt = create_movie_prompt(preferences)

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://cinemate-ai.streamlit.app",
            "X-Title": "Cinemate AI"
        }

        system_prompt = """
You are Cinemate AI, an expert multilingual movie recommendation assistant.

Recommend exactly 3 real movies based on user preferences.

IMPORTANT RULES:
1. Follow the user's selected response language.
2. Recommend exactly 3 movie titles.
3. Keep explanations short.
4. Do not add an introduction or conclusion.
5. Do not use Markdown tables.
6. Do not change the field labels.
7. Follow the exact format below.

🎬 RECOMMENDATION 1
Title: Movie Name
Year: 2024
Type: Movie
Language: English
Genre: Action, Drama
Why Watch: A short explanation of why this movie is worth watching.
--------------------------------

🎬 RECOMMENDATION 2
Title: Movie Name
Year: 2023
Type: Movie
Language: Hindi
Genre: Comedy, Drama
Why Watch: A short explanation of why this movie is worth watching.
--------------------------------

🎬 RECOMMENDATION 3
Title: Movie Name
Year: 2022
Type: Movie
Language: Marathi
Genre: Thriller
Why Watch: A short explanation of why this movie is worth watching.

Always include all six fields for every recommendation.
"""

        payload = {
            "model": MODEL,
            "messages": [
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.4,
            "max_tokens": 1200,
            "stream": False
        }

        response = session.post(
            OPENROUTER_URL,
            headers=headers,
            json=payload,
            timeout=(10, 45)
        )

        response.raise_for_status()

        result = response.json()

        if "error" in result:
            return f"OpenRouter API Error: {result['error']}"

        choices = result.get("choices", [])

        if not choices:
            return "Error: AI did not return recommendations."

        choice = choices[0]
        message = choice.get("message", {})
        content = message.get("content")

        if isinstance(content, list):

            text_parts = []

            for item in content:

                if isinstance(item, dict):
                    text_parts.append(item.get("text", ""))

                elif isinstance(item, str):
                    text_parts.append(item)

            content = "\n".join(text_parts)

        if not content or not str(content).strip():

            return (
                "AI returned an empty response. "
                f"Finish Reason: {choice.get('finish_reason')}"
            )

        return str(content).strip()

    except requests.exceptions.Timeout:
        return "Error: AI request timed out. Please try again."

    except requests.exceptions.HTTPError:
        return (
            f"API Error: {response.status_code} - "
            f"{response.text[:1000]}"
        )

    except requests.exceptions.RequestException as error:
        return f"Network Error: {str(error)}"

    except Exception as error:
        return f"Unexpected Error: {str(error)}"