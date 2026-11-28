import os
import requests

from pathlib import Path
from dotenv import load_dotenv
from backend.prompt import create_movie_prompt


# =====================================
# LOAD ENVIRONMENT VARIABLES
# =====================================

BASE_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BASE_DIR / ".env"

load_dotenv(dotenv_path=ENV_PATH, override=True)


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

    api_key = os.getenv("OPENROUTER_API_KEY", "").strip()

    if not api_key:
        return "Error: OpenRouter API key not found."

    try:

        # Generate user prompt
        prompt = create_movie_prompt(preferences)

        # API Headers
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "http://localhost:8501",
            "X-Title": "Cinemate AI"
        }

        # Strict output format for frontend parser
        system_prompt = """
You are Cinemate AI, an expert multilingual movie recommendation assistant.

Recommend exactly 3 real movies or TV shows based on user preferences.

IMPORTANT RULES:
1. Follow the user's selected response language.
2. Recommend exactly 3 titles.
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

        # Request Payload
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

        # Send API Request
        response = session.post(
            OPENROUTER_URL,
            headers=headers,
            json=payload,
            timeout=(10, 45)
        )

        response.raise_for_status()

        result = response.json()

        # Check API Error
        if "error" in result:
            return f"OpenRouter API Error: {result['error']}"

        # Extract choices
        choices = result.get("choices", [])

        if not choices:
            return "Error: AI did not return recommendations."

        choice = choices[0]

        message = choice.get("message", {})

        content = message.get("content")

        # Handle list response
        if isinstance(content, list):

            text_parts = []

            for item in content:

                if isinstance(item, dict):
                    text_parts.append(item.get("text", ""))

                elif isinstance(item, str):
                    text_parts.append(item)

            content = "\n".join(text_parts)

        # Check empty response
        if not content or not str(content).strip():

            return (
                "AI returned an empty response. "
                f"Finish Reason: {choice.get('finish_reason')}"
            )

        return str(content).strip()

    # =====================================
    # ERROR HANDLING
    # =====================================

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