import os
import requests
import streamlit as st

from pathlib import Path
from dotenv import load_dotenv
from difflib import SequenceMatcher


# ==========================================
# PROJECT CONFIGURATION
# ==========================================

ROOT_DIR = Path(__file__).resolve().parent.parent

load_dotenv(ROOT_DIR / ".env")

TMDB_BASE_URL = "https://api.themoviedb.org/3"

POSTER_BASE_URL = "https://image.tmdb.org/t/p/w500"

BACKDROP_BASE_URL = "https://image.tmdb.org/t/p/w1280"


# ==========================================
# API KEY
# ==========================================

def get_api_key(key_name):

    try:

        if key_name in st.secrets:

            value = st.secrets[key_name]

            if value:
                return str(value).strip()

    except Exception:
        pass

    return os.getenv(key_name, "").strip()


TMDB_API_KEY = get_api_key("TMDB_API_KEY")

OMDB_API_KEY = get_api_key("OMDB_API_KEY")


# ==========================================
# TMDB REQUEST
# ==========================================

def tmdb_request(endpoint, params=None):

    if not TMDB_API_KEY:
        raise ValueError("TMDB API key not found in .env file.")

    request_params = dict(params or {})

    request_params["api_key"] = TMDB_API_KEY

    response = requests.get(
        f"{TMDB_BASE_URL}{endpoint}",
        params=request_params,
        timeout=20
    )

    response.raise_for_status()

    return response.json()


# ==========================================
# TITLE MATCHING
# ==========================================

def calculate_title_similarity(first, second):

    first = (first or "").lower().strip()

    second = (second or "").lower().strip()

    return SequenceMatcher(
        None,
        first,
        second
    ).ratio()


def find_best_result(results, title, year=None):

    if not results:
        return None

    best_result = None

    best_score = -1

    for item in results:

        candidate_title = (
            item.get("title")
            or item.get("name")
            or ""
        )

        score = calculate_title_similarity(
            title,
            candidate_title
        )

        if year:

            release_date = (
                item.get("release_date")
                or item.get("first_air_date")
                or ""
            )

            candidate_year = release_date[:4]

            if candidate_year == str(year):
                score += 0.25

        if score > best_score:

            best_score = score

            best_result = item

    if best_score < 0.45:
        return None

    return best_result


# ==========================================
# CONTENT SEARCH
# ==========================================

def search_content(query, content_type=None, year=None):

    if not query or not query.strip():
        return None

    query = query.strip()

    try:

        # MOVIE SEARCH

        if content_type == "Movie":

            data = tmdb_request(
                "/search/movie",
                {
                    "query": query,
                    "include_adult": False
                }
            )

            results = data.get("results", [])

            best = find_best_result(
                results,
                query,
                year
            )

            if best:
                return get_movie_details(best["id"])

            return None

        # TV SHOW / WEB SERIES SEARCH

        if content_type in ["TV Show", "Web Series"]:

            data = tmdb_request(
                "/search/tv",
                {
                    "query": query
                }
            )

            results = data.get("results", [])

            best = find_best_result(
                results,
                query,
                year
            )

            if best:

                details = get_tv_details(best["id"])

                if details:
                    details["content_type"] = content_type

                return details

            return None

        # SEARCH ALL CONTENT TYPES

        data = tmdb_request(
            "/search/multi",
            {
                "query": query,
                "include_adult": False
            }
        )

        results = [
            item for item in data.get("results", [])
            if item.get("media_type") in ["movie", "tv"]
        ]

        best = find_best_result(
            results,
            query,
            year
        )

        if not best:
            return None

        if best.get("media_type") == "movie":

            return get_movie_details(best["id"])

        return get_tv_details(best["id"])

    except requests.exceptions.RequestException as error:

        print(f"TMDB Search Error: {error}")

        return None

    except (ValueError, KeyError, TypeError) as error:

        print(f"Content Search Error: {error}")

        return None


# ==========================================
# BACKWARD COMPATIBILITY
# ==========================================

def search_movie(movie_name):

    return search_content(
        movie_name,
        content_type="Movie"
    )


def search_tv(show_name):

    return search_content(
        show_name,
        content_type="TV Show"
    )


# ==========================================
# MOVIE DETAILS
# ==========================================

def get_movie_details(movie_id):

    try:

        data = tmdb_request(
            f"/movie/{movie_id}",
            {
                "append_to_response": (
                    "videos,credits,external_ids"
                )
            }
        )

        videos = data.get("videos", {}).get("results", [])

        trailer = next(
            (
                video.get("key")
                for video in videos
                if video.get("site") == "YouTube"
                and video.get("type") == "Trailer"
            ),
            None
        )

        credits = data.get("credits", {})

        crew = credits.get("crew", [])

        director = next(
            (
                person.get("name")
                for person in crew
                if person.get("job") == "Director"
            ),
            "Not Available"
        )

        cast = [
            person.get("name")
            for person in credits.get("cast", [])[:8]
        ]

        external_ids = data.get("external_ids", {})

        imdb_id = external_ids.get("imdb_id")

        return {

            "id": data.get("id"),

            "title": data.get("title", ""),

            "name": data.get("title", ""),

            "content_type": "Movie",

            "overview": data.get("overview", ""),

            "poster": (
                POSTER_BASE_URL + data["poster_path"]
                if data.get("poster_path")
                else None
            ),

            "backdrop": (
                BACKDROP_BASE_URL + data["backdrop_path"]
                if data.get("backdrop_path")
                else None
            ),

            "rating": data.get("vote_average", 0),

            "vote_count": data.get("vote_count", 0),

            "release_date": data.get("release_date", ""),

            "release_year": (
                data.get("release_date", "")[:4]
            ),

            "genres": [
                genre["name"]
                for genre in data.get("genres", [])
            ],

            "language": data.get(
                "original_language",
                ""
            ),

            "runtime": data.get("runtime"),

            "director": director,

            "cast": cast,

            "trailer": trailer,

            "imdb_id": imdb_id,

            "imdb_rating": get_imdb_rating(imdb_id),

            "production_companies": [
                company["name"]
                for company in data.get(
                    "production_companies", []
                )
            ],

            "production_countries": [
                country["name"]
                for country in data.get(
                    "production_countries", []
                )
            ],

            "budget": data.get("budget", 0),

            "revenue": data.get("revenue", 0),

            "status": data.get("status", ""),

            "popularity": data.get("popularity", 0),

            "homepage": data.get("homepage", "")

        }

    except requests.exceptions.RequestException as error:

        print(f"Movie Details Error: {error}")

        return None

    except (ValueError, KeyError, TypeError) as error:

        print(f"Movie Data Error: {error}")

        return None


# ==========================================
# TV SHOW / WEB SERIES DETAILS
# ==========================================

def get_tv_details(show_id):

    try:

        data = tmdb_request(
            f"/tv/{show_id}",
            {
                "append_to_response": (
                    "videos,credits,external_ids"
                )
            }
        )

        videos = data.get("videos", {}).get("results", [])

        trailer = next(
            (
                video.get("key")
                for video in videos
                if video.get("site") == "YouTube"
                and video.get("type") == "Trailer"
            ),
            None
        )

        credits = data.get("credits", {})

        cast = [
            person.get("name")
            for person in credits.get("cast", [])[:8]
        ]

        creators = [
            person.get("name")
            for person in data.get("created_by", [])
        ]

        external_ids = data.get("external_ids", {})

        imdb_id = external_ids.get("imdb_id")

        return {

            "id": data.get("id"),

            "title": data.get("name", ""),

            "name": data.get("name", ""),

            "content_type": "TV Show",

            "overview": data.get("overview", ""),

            "poster": (
                POSTER_BASE_URL + data["poster_path"]
                if data.get("poster_path")
                else None
            ),

            "backdrop": (
                BACKDROP_BASE_URL + data["backdrop_path"]
                if data.get("backdrop_path")
                else None
            ),

            "rating": data.get("vote_average", 0),

            "vote_count": data.get("vote_count", 0),

            "release_date": data.get("first_air_date", ""),

            "release_year": (
                data.get("first_air_date", "")[:4]
            ),

            "genres": [
                genre["name"]
                for genre in data.get("genres", [])
            ],

            "language": data.get(
                "original_language",
                ""
            ),

            "number_of_seasons": data.get(
                "number_of_seasons", 0
            ),

            "number_of_episodes": data.get(
                "number_of_episodes", 0
            ),

            "creators": creators,

            "cast": cast,

            "trailer": trailer,

            "imdb_id": imdb_id,

            "imdb_rating": get_imdb_rating(imdb_id),

            "production_companies": [
                company["name"]
                for company in data.get(
                    "production_companies", []
                )
            ],

            "production_countries": [
                country["name"]
                for country in data.get(
                    "production_countries", []
                )
            ],

            "status": data.get("status", ""),

            "popularity": data.get("popularity", 0),

            "homepage": data.get("homepage", "")

        }

    except requests.exceptions.RequestException as error:

        print(f"TV Details Error: {error}")

        return None

    except (ValueError, KeyError, TypeError) as error:

        print(f"TV Data Error: {error}")

        return None


# ==========================================
# LATEST MOVIES
# ==========================================

@st.cache_data(ttl=3600, show_spinner=False)
def get_latest_movies():

    try:

        data = tmdb_request(
            "/movie/now_playing",
            {
                "language": "en-US",
                "region": "IN",
                "page": 1
            }
        )

        movies = []

        for movie in data.get("results", [])[:5]:

            movies.append({

                "id": movie.get("id"),

                "title": movie.get("title", ""),

                "poster": (
                    POSTER_BASE_URL + movie["poster_path"]
                    if movie.get("poster_path")
                    else None
                ),

                "backdrop": (
                    BACKDROP_BASE_URL + movie["backdrop_path"]
                    if movie.get("backdrop_path")
                    else None
                ),

                "rating": movie.get("vote_average", 0),

                "release_date": movie.get("release_date", ""),

                "overview": movie.get("overview", ""),

                "language": movie.get(
                    "original_language",
                    ""
                )

            })

        return movies

    except requests.exceptions.RequestException as error:

        print(f"Latest Movies Error: {error}")

        return []


# ==========================================
# IMDB RATING
# ==========================================

def get_imdb_rating(imdb_id):

    if not OMDB_API_KEY or not imdb_id:

        return "Not Available"

    try:

        response = requests.get(
            "https://www.omdbapi.com/",
            params={
                "i": imdb_id,
                "apikey": OMDB_API_KEY
            },
            timeout=15
        )

        response.raise_for_status()

        data = response.json()

        if data.get("Response") == "True":

            return data.get(
                "imdbRating",
                "Not Available"
            )

        return "Not Available"

    except requests.exceptions.RequestException as error:

        print(f"IMDb Rating Error: {error}")

        return "Not Available"


# ==================================================
# WEEKLY TOP 10 MOVIES
# BOLLYWOOD + MOLLYWOOD + TRENDING
# ==================================================

@st.cache_data(ttl=3600, show_spinner=False)
def get_weekly_trending_movies():

    try:

        movies = []

        added_ids = set()

        # ------------------------------------------
        # HELPER FUNCTION
        # ------------------------------------------

        def add_movies(results, limit):

            added = 0

            for item in results:

                if added >= limit:
                    break

                movie_id = item.get("id")

                poster_path = item.get("poster_path")

                if not movie_id or not poster_path:
                    continue

                if movie_id in added_ids:
                    continue

                added_ids.add(movie_id)

                movies.append({

                    "id": movie_id,

                    "title": item.get("title", ""),

                    "name": item.get("title", ""),

                    "content_type": "Movie",

                    "poster": POSTER_BASE_URL + poster_path,

                    "backdrop": (
                        BACKDROP_BASE_URL + item["backdrop_path"]
                        if item.get("backdrop_path")
                        else None
                    ),

                    "rating": item.get("vote_average", 0),

                    "vote_count": item.get("vote_count", 0),

                    "release_date": item.get("release_date", ""),

                    "release_year": (
                        item.get("release_date", "")[:4]
                    ),

                    "overview": item.get("overview", ""),

                    "language": item.get(
                        "original_language", ""
                    )

                })

                added += 1

        # ------------------------------------------
        # 1. BOLLYWOOD MOVIES - HINDI
        # ------------------------------------------

        hindi_data = tmdb_request(
            "/discover/movie",
            {
                "language": "en-US",
                "with_original_language": "hi",
                "with_origin_country": "IN",
                "sort_by": "popularity.desc",
                "region": "IN",
                "include_adult": False,
                "page": 1
            }
        )

        add_movies(
            hindi_data.get("results", []),
            3
        )

        # ------------------------------------------
        # 2. MOLLYWOOD MOVIES - MALAYALAM
        # ------------------------------------------

        malayalam_data = tmdb_request(
            "/discover/movie",
            {
                "language": "en-US",
                "with_original_language": "ml",
                "with_origin_country": "IN",
                "sort_by": "popularity.desc",
                "region": "IN",
                "include_adult": False,
                "page": 1
            }
        )

        add_movies(
            malayalam_data.get("results", []),
            3
        )

        # ------------------------------------------
        # 3. OTHER WEEKLY TRENDING MOVIES
        # ------------------------------------------

        trending_data = tmdb_request(
            "/trending/movie/week",
            {
                "language": "en-US",
                "page": 1
            }
        )

        add_movies(
            trending_data.get("results", []),
            10 - len(movies)
        )

        return movies[:10]

    except Exception as error:

        print(f"Weekly Movies Error: {error}")

        return []


# ==================================================
# WEEKLY TOP 10 TV SHOWS
# ==================================================

@st.cache_data(ttl=3600, show_spinner=False)
def get_weekly_trending_tv():

    try:

        data = tmdb_request(
            "/trending/tv/week",
            {
                "language": "en-US",
                "page": 1
            }
        )

        shows = []

        for item in data.get("results", []):

            if len(shows) >= 10:
                break

            if not item.get("poster_path"):
                continue

            shows.append({

                "id": item.get("id"),

                "title": item.get("name", ""),

                "name": item.get("name", ""),

                "content_type": "TV Show",

                "poster": (
                    POSTER_BASE_URL + item["poster_path"]
                ),

                "backdrop": (
                    BACKDROP_BASE_URL + item["backdrop_path"]
                    if item.get("backdrop_path")
                    else None
                ),

                "rating": item.get("vote_average", 0),

                "release_date": item.get("first_air_date", ""),

                "overview": item.get("overview", "")

            })

        return shows

    except Exception as error:

        print(f"Weekly TV Shows Error: {error}")

        return []


# ==================================================
# TOP 10 POPULAR WEB SERIES
# ==================================================

@st.cache_data(ttl=3600, show_spinner=False)
def get_weekly_trending_series():

    try:

        data = tmdb_request(
            "/tv/popular",
            {
                "language": "en-US",
                "page": 1
            }
        )

        series = []

        for item in data.get("results", []):

            if len(series) >= 10:
                break

            if not item.get("poster_path"):
                continue

            series.append({

                "id": item.get("id"),

                "title": item.get("name", ""),

                "name": item.get("name", ""),

                "content_type": "Web Series",

                "poster": (
                    POSTER_BASE_URL + item["poster_path"]
                ),

                "backdrop": (
                    BACKDROP_BASE_URL + item["backdrop_path"]
                    if item.get("backdrop_path")
                    else None
                ),

                "rating": item.get("vote_average", 0),

                "release_date": item.get("first_air_date", ""),

                "overview": item.get("overview", "")

            })

        return series

    except Exception as error:

        print(f"Popular Series Error: {error}")

        return []