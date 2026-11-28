import os
import requests
import streamlit as st

from pathlib import Path
from dotenv import load_dotenv


# ==========================================
# LOAD ENVIRONMENT VARIABLES
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


# ==========================================
# API KEY CONFIGURATION
# ==========================================

def get_api_key(key_name):

    # First check Streamlit Cloud Secrets
    try:
        key = st.secrets.get(key_name, "")
    except Exception:
        key = ""

    # Fallback to local .env
    if not key:
        key = os.getenv(key_name, "")

    return key.strip()


TMDB_API_KEY = get_api_key("TMDB_API_KEY")
OMDB_API_KEY = get_api_key("OMDB_API_KEY")


TMDB_BASE_URL = "https://api.themoviedb.org/3"

TMDB_IMAGE_URL = "https://image.tmdb.org/t/p/w500"

TMDB_BACKDROP_URL = "https://image.tmdb.org/t/p/w1280"


# ==========================================
# SEARCH MOVIE
# ==========================================

def search_movie(movie_name):

    if not TMDB_API_KEY:
        raise ValueError("TMDB_API_KEY not found in Secrets or .env file.")

    url = f"{TMDB_BASE_URL}/search/movie"

    params = {
        "api_key": TMDB_API_KEY,
        "query": movie_name,
        "include_adult": False
    }

    try:

        response = requests.get(
            url,
            params=params,
            timeout=20
        )

        response.raise_for_status()

        data = response.json()

        results = data.get("results", [])

        if not results:
            return None

        movie_id = results[0].get("id")

        if not movie_id:
            return None

        return get_movie_details(movie_id)

    except requests.RequestException as error:

        print("Movie Search Error:", error)

        return None


# ==========================================
# IMDb RATING
# ==========================================

def get_imdb_rating(imdb_id):

    if not OMDB_API_KEY or not imdb_id:
        return "Not Available"

    url = "https://www.omdbapi.com/"

    params = {
        "apikey": OMDB_API_KEY,
        "i": imdb_id
    }

    try:

        response = requests.get(
            url,
            params=params,
            timeout=15
        )

        response.raise_for_status()

        data = response.json()

        if data.get("Response") == "True":

            return data.get(
                "imdbRating",
                "Not Available"
            )

    except requests.RequestException as error:

        print("IMDb Error:", error)

    return "Not Available"


# ==========================================
# GET MOVIE DETAILS
# ==========================================

def get_movie_details(movie_id):

    if not TMDB_API_KEY:
        raise ValueError("TMDB_API_KEY not found in Secrets or .env file.")

    url = f"{TMDB_BASE_URL}/movie/{movie_id}"

    params = {
        "api_key": TMDB_API_KEY,
        "append_to_response": "videos,credits,external_ids"
    }

    try:

        response = requests.get(
            url,
            params=params,
            timeout=20
        )

        response.raise_for_status()

        movie = response.json()

    except requests.RequestException as error:

        print("Movie Details Error:", error)

        return None

    # ======================================
    # CREDITS
    # ======================================

    credits = movie.get("credits", {})

    crew = credits.get("crew", [])

    cast = credits.get("cast", [])

    directors = [
        person.get("name")
        for person in crew
        if person.get("job") == "Director"
    ]

    producers = [
        person.get("name")
        for person in crew
        if person.get("job") == "Producer"
    ]

    writers = [
        person.get("name")
        for person in crew
        if person.get("job") in [
            "Writer",
            "Screenplay"
        ]
    ]

    actors = [
        person.get("name")
        for person in cast[:10]
    ]

    # ======================================
    # GENRES
    # ======================================

    genres = [
        genre.get("name")
        for genre in movie.get("genres", [])
    ]

    # ======================================
    # PRODUCTION COMPANIES
    # ======================================

    companies = [
        company.get("name")
        for company in movie.get(
            "production_companies",
            []
        )
    ]

    # ======================================
    # PRODUCTION COUNTRIES
    # ======================================

    countries = [
        country.get("name")
        for country in movie.get(
            "production_countries",
            []
        )
    ]

    # ======================================
    # TRAILER
    # ======================================

    trailer = None

    videos = movie.get(
        "videos",
        {}
    ).get("results", [])

    for video in videos:

        if (
            video.get("site") == "YouTube"
            and video.get("type") == "Trailer"
        ):

            trailer = (
                "https://www.youtube.com/watch?v="
                + video.get("key", "")
            )

            break

    # ======================================
    # IMDb INFORMATION
    # ======================================

    external_ids = movie.get(
        "external_ids",
        {}
    )

    imdb_id = external_ids.get("imdb_id")

    imdb_rating = get_imdb_rating(imdb_id)

    # ======================================
    # RELEASE DATE
    # ======================================

    release_date = movie.get(
        "release_date",
        ""
    )

    release_year = (
        release_date[:4]
        if release_date
        else "Not Available"
    )

    # ======================================
    # RUNTIME
    # ======================================

    runtime = movie.get("runtime")

    if runtime:

        hours = runtime // 60

        minutes = runtime % 60

        runtime_text = f"{hours}h {minutes}m"

    else:

        runtime_text = "Not Available"

    # ======================================
    # POSTER
    # ======================================

    poster = None

    if movie.get("poster_path"):

        poster = (
            TMDB_IMAGE_URL
            + movie.get("poster_path")
        )

    # ======================================
    # BACKDROP
    # ======================================

    backdrop = None

    if movie.get("backdrop_path"):

        backdrop = (
            TMDB_BACKDROP_URL
            + movie.get("backdrop_path")
        )

    # ======================================
    # FINAL MOVIE DICTIONARY
    # ======================================

    movie_details = {

        "id": movie.get("id"),

        "title": movie.get("title"),

        "original_title": movie.get(
            "original_title"
        ),

        "poster": poster,

        "backdrop": backdrop,

        "rating": movie.get("vote_average"),

        "imdb_rating": imdb_rating,

        "release_date": release_date,

        "release_year": release_year,

        "overview": movie.get("overview"),

        "tagline": movie.get("tagline"),

        "runtime": runtime_text,

        "genres": genres,

        "language": movie.get(
            "original_language"
        ),

        "director": directors,

        "actors": actors,

        "cast": actors,

        "producers": producers,

        "writers": writers,

        "production_companies": companies,

        "production_countries": countries,

        "budget": movie.get("budget"),

        "revenue": movie.get("revenue"),

        "status": movie.get("status"),

        "vote_count": movie.get("vote_count"),

        "popularity": movie.get("popularity"),

        "imdb_id": imdb_id,

        "trailer": trailer,

        "homepage": movie.get("homepage")

    }

    return movie_details