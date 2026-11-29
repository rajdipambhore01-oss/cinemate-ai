import os
import requests

from pathlib import Path
from dotenv import load_dotenv

from backend.prompt import create_movie_prompt


# ==========================================
# PROJECT CONFIGURATION
# ==========================================

ROOT_DIR = Path(__file__).resolve().parent.parent

ENV_PATH = ROOT_DIR / ".env"

load_dotenv(dotenv_path=ENV_PATH)


# ==========================================
# OPENROUTER CONFIGURATION
# ==========================================

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

MODEL = "openrouter/free"


# ==========================================
# AI RECOMMENDATION ENGINE
# ==========================================

def get_movie_recommendations(preferences):

    try:

        # ----------------------------------
        # GET API KEY
        # ----------------------------------

        api_key = os.getenv("OPENROUTER_API_KEY")

        if not api_key:

            return (
                "Error: OpenRouter API key not found. "
                "Please check your .env file."
            )

        # ----------------------------------
        # CREATE AI PROMPT
        # ----------------------------------

        prompt = create_movie_prompt(preferences)

        # ----------------------------------
        # REQUEST HEADERS
        # ----------------------------------

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "http://localhost:8501",
            "X-Title": "CINEMATE AI"
        }

        # ----------------------------------
        # REQUEST PAYLOAD
        # ----------------------------------

        payload = {

            "model": MODEL,

            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are CINEMATE AI, a professional "
                        "entertainment recommendation assistant. "
                        "Follow the user's search intent carefully. "
                        "Return only valid JSON as requested."
                    )
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],

            "temperature": 0.4,

            "max_tokens": 5000

        }

        # ----------------------------------
        # SEND API REQUEST
        # ----------------------------------

        response = requests.post(
            OPENROUTER_URL,
            headers=headers,
            json=payload,
            timeout=90
        )

        # ----------------------------------
        # CHECK API RESPONSE
        # ----------------------------------

        if response.status_code != 200:

            return (
                f"API Error: {response.status_code} - "
                f"{response.text[:1000]}"
            )

        result = response.json()

        # ----------------------------------
        # EXTRACT AI RESPONSE
        # ----------------------------------

        choices = result.get("choices", [])

        if not choices:

            return (
                "Error: AI returned an empty response. "
                "Please try again."
            )

        message = choices[0].get("message", {})

        recommendations = message.get("content", "")

        # ----------------------------------
        # VALIDATE RESPONSE
        # ----------------------------------

        if isinstance(recommendations, list):

            recommendations = "".join(
                item.get("text", "")
                for item in recommendations
                if isinstance(item, dict)
            )

        if not recommendations:

            return (
                "Error: Unexpected response received "
                "from AI provider."
            )

        return recommendations.strip()

    # ======================================
    # ERROR HANDLING
    # ======================================

    except requests.exceptions.Timeout:

        return (
            "Error: AI request timed out. "
            "Please try again."
        )

    except requests.exceptions.HTTPError as error:

        return f"API Error: {str(error)}"

    except requests.exceptions.ConnectionError as error:

        return f"Network Error: {str(error)}"

    except requests.exceptions.RequestException as error:

        return f"Request Error: {str(error)}"

    except ValueError:

        return (
            "Error: Invalid response received "
            "from AI provider."
        )

    except Exception as error:

        return f"Unexpected Error: {str(error)}"