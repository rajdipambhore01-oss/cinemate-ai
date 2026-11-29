import sys
import re
import json
import html
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import streamlit as st
import streamlit.components.v1 as components

from backend.ai_engine import get_movie_recommendations

from backend.movie_api import (
    search_movie,
    search_content,
    get_latest_movies,
    get_weekly_trending_movies,
    get_weekly_trending_tv,
    get_weekly_trending_series,
)

from backend.auth import (
    register_user,
    login_user,
    init_db,
    add_favorite,
    get_user_favorites,
    remove_favorite,
    google_login_user,
    get_all_users,
)


# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="CINEMATE AI | Movie Discovery",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ==================================================
# SESSION STATE
# ==================================================

defaults = {
    "movie_results": [],
    "ai_response": "",
    "saved_movie_preferences": {},
    "favorite_movies": [],
    "searched_movie": None,
    "logged_in": False,
    "current_user": None,
    "auth_view": "welcome",
    "ai_search_results": [],
    "ai_search_query": "",
    "auth_provider": "email",
    "google_login_processed": False,
}

for key, value in defaults.items():

    if key not in st.session_state:

        st.session_state[key] = value


# ==================================================
# FUTURISTIC THEME
# ==================================================

st.markdown("""
<style>

@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@400;500;600;700;800;900&family=Inter:wght@400;500;600;700;800&display=swap');

:root {
    --bg:#08090F;
    --card:#151722;
    --red:#E50914;
    --red-light:#FF3045;
    --purple:#8B5CF6;
}

html, body, [class*="css"] {
    font-family:'Inter',sans-serif;
}

.stApp {
    background:
    radial-gradient(circle at 10% 10%,rgba(229,9,20,.15),transparent 30%),
    radial-gradient(circle at 90% 20%,rgba(139,92,246,.12),transparent 30%),
    #08090F;

    color:#FFF;
}

.block-container {
    max-width:1450px;
    padding-top:2rem;
    padding-bottom:3rem;
}

#MainMenu, footer {
    visibility:hidden;
}

header[data-testid="stHeader"] {
    background:transparent;
}

[data-testid="stSidebar"] {
    background:linear-gradient(180deg,#171824,#090A11);
    border-right:1px solid rgba(229,9,20,.35);
}

[data-testid="stSidebar"] h1 {
    color:#FF3045!important;
    font-family:'Outfit',sans-serif;
    font-weight:900;
}

h1,h2,h3,h4 {
    font-family:'Outfit',sans-serif!important;
    color:#FFF!important;
}

h1 {
    font-weight:900!important;
}

h2,h3 {
    font-weight:800!important;
}

p,li {
    color:#D0D2DD;
}

.brand-name {
    font-family:'Outfit',sans-serif;
    font-size:42px;
    font-weight:900;
    letter-spacing:3px;

    background:linear-gradient(
        90deg,
        #FF3045,
        #E50914,
        #A855F7
    );

    -webkit-background-clip:text;
    -webkit-text-fill-color:transparent;
}

[data-testid="stVerticalBlockBorderWrapper"] {
    background:linear-gradient(145deg,#191B28,#10111A);
    border:1px solid #303244;
    border-radius:16px;
    transition:all .3s ease;
}

[data-testid="stVerticalBlockBorderWrapper"]:hover {
    border-color:#E50914;
    box-shadow:0 8px 28px rgba(229,9,20,.17);
}

.stButton button,
.stFormSubmitButton button,
.stLinkButton a {

    background:linear-gradient(110deg,#E50914,#B20710)!important;
    color:#FFF!important;

    border:1px solid rgba(255,255,255,.15)!important;
    border-radius:10px!important;

    font-weight:800!important;
    min-height:46px;

    transition:all .25s ease!important;

    box-shadow:0 4px 15px rgba(229,9,20,.20);
}

.stButton button:hover,
.stFormSubmitButton button:hover,
.stLinkButton a:hover {

    background:linear-gradient(110deg,#FF3045,#8B5CF6)!important;
    border-color:#FF3045!important;
    transform:translateY(-3px);
}

.stTextInput input,
.stTextArea textarea {

    background:#171925!important;
    color:#FFF!important;

    border:1px solid #45485E!important;
    border-radius:10px!important;
}

.stTextInput input::placeholder,
.stTextArea textarea::placeholder {
    color:#9297AA!important;
    opacity:1!important;
}

.stTextInput input:focus,
.stTextArea textarea:focus {

    border:1px solid #FF3045!important;

    box-shadow:0 0 0 2px rgba(229,9,20,.20)!important;
}

div[data-baseweb="select"]>div {

    background:#171925!important;
    border:1px solid #45485E!important;
    border-radius:10px!important;
}

div[data-baseweb="select"] span,
div[data-baseweb="menu"] * {
    color:#FFF!important;
}

.stTextInput label,
.stTextArea label,
.stSelectbox label,
.stMultiSelect label {

    color:#F5F5FA!important;
    font-weight:700!important;
}

div[role="radiogroup"] {
    display:flex;
    flex-wrap:wrap;
    gap:10px;
}

div[role="radiogroup"]>label {

    background:#191B28!important;
    border:1px solid #383B50!important;
    border-radius:10px!important;
    padding:10px 18px!important;
}

div[role="radiogroup"]>label p,
div[role="radiogroup"]>label span {

    color:#FFF!important;
    font-weight:800!important;
}

div[role="radiogroup"]>label:has(input:checked) {

    background:linear-gradient(110deg,#E50914,#8B5CF6)!important;
    border-color:#FF3045!important;
}

[data-testid="stImage"] img {

    border-radius:13px;
    border:1px solid #393B50;
    transition:all .3s ease;
}

[data-testid="stImage"] img:hover {
    transform:scale(1.02);
    border-color:#FF3045;
}

[data-testid="stExpander"] {
    background:#151722;
    border:1px solid #393B50;
    border-radius:12px;
}

[data-testid="stMetric"] {

    background:#171925;
    border:1px solid #393B50;
    padding:15px;
    border-radius:12px;
}

[data-testid="stMetricValue"] {
    color:#FF3045!important;
}

.custom-footer {

    text-align:center;
    color:#9297AA;
    padding:25px 10px;
    font-size:12px;
    letter-spacing:2px;
}

</style>
""", unsafe_allow_html=True)


# ==================================================
# COMMON HELPERS
# ==================================================

def load_favorites():

    user = st.session_state.get("current_user")

    if not user:

        st.session_state["favorite_movies"] = []

        return

    st.session_state["favorite_movies"] = get_user_favorites(
        user["id"]
    )


def refresh_favorites():

    load_favorites()


def get_google_claim(claim_name, default=None):

    """Safely read a claim returned by Streamlit's OpenID Connect login."""

    try:

        return getattr(st.user, claim_name)

    except Exception:

        try:

            return st.user.get(claim_name, default)

        except Exception:

            return default


def google_login_button():

    st.markdown(
        "<div style='text-align:center;color:#AEB2C2;margin:12px 0;'>OR CONTINUE WITH</div>",
        unsafe_allow_html=True
    )

    if st.button(
        "🌐 CONTINUE WITH GOOGLE",
        use_container_width=True,
        key=f"google_login_{st.session_state.get('auth_view', 'welcome')}"
    ):

        try:

            st.login()

        except Exception as error:

            st.error(
                f"Google Login could not start: {error}"
            )


def process_google_login():

    """Create/link the Google account once per authenticated login session."""

    try:

        is_logged_in = bool(
            get_google_claim("is_logged_in", False)
        )

    except Exception:

        is_logged_in = False

    if not is_logged_in or st.session_state.get(
        "google_login_processed"
    ):

        return

    full_name = get_google_claim("name", "")

    email = get_google_claim("email", "")

    google_sub = get_google_claim("sub", "")

    email_verified = get_google_claim(
        "email_verified",
        False
    )

    if isinstance(email_verified, str):

        email_verified = (
            email_verified.strip().lower() == "true"
        )

    if not email or not google_sub or not email_verified:

        st.error(
            "Google account email could not be verified. "
            "Please try another Google account."
        )

        return

    success, user, message = google_login_user(
        full_name,
        email,
        google_sub
    )

    if success:

        st.session_state["logged_in"] = True

        st.session_state["current_user"] = user

        st.session_state["auth_provider"] = "google"

        st.session_state["google_login_processed"] = True

        st.session_state["auth_view"] = "welcome"

        st.session_state["favorite_movies"] = get_user_favorites(
            user["id"]
        )

        st.rerun()

    else:

        st.error(
            message or "Google Login failed."
        )


def is_admin():

    user = st.session_state.get("current_user") or {}

    try:

        admin_email = str(
            st.secrets["admin"]["email"]
        ).strip().lower()

    except Exception:

        admin_email = "rajdipambhore01@gmail.com"

    return (
        bool(user.get("email"))
        and user.get("email", "").strip().lower() == admin_email
    )


def show_admin_dashboard():

    st.title(
        "🛡️ CINEMATE AI — ADMIN DASHBOARD"
    )

    st.caption(
        "Registered user accounts and login activity. "
        "Visible only to the configured administrator."
    )

    try:

        users = get_all_users() or []

    except Exception as error:

        st.error(
            f"Unable to load user records: {error}"
        )

        return

    rows = [dict(row) for row in users]

    total_users = len(rows)

    google_users = sum(
        1 for row in rows if row.get("google_sub")
    )

    email_users = total_users - google_users

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "TOTAL REGISTERED USERS",
        total_users
    )

    c2.metric(
        "GOOGLE ACCOUNTS",
        google_users
    )

    c3.metric(
        "EMAIL ACCOUNTS",
        email_users
    )

    st.divider()

    query = st.text_input(
        "🔎 Search by name or email",
        key="admin_user_search"
    ).strip().lower()

    if query:

        rows = [
            row for row in rows
            if query in str(row.get("full_name", "")).lower()
            or query in str(row.get("email", "")).lower()
        ]

    display_rows = []

    for row in rows:

        display_rows.append({

            "Full Name": row.get("full_name", ""),

            "Email": row.get("email", ""),

            "Account Created": row.get(
                "created_at",
                "Not available"
            ),

            "Last Login": row.get(
                "last_login",
                "Not available"
            ),

            "Total Logins": row.get(
                "login_count",
                0
            ),

            "Login Method": row.get("login_method") or (
                "Google" if row.get("google_sub") else "Email"
            ),

        })

    if display_rows:

        st.dataframe(
            display_rows,
            use_container_width=True,
            hide_index=True
        )

        st.caption(
            f"Showing {len(display_rows)} user account(s)."
        )

    else:

        st.info(
            "No registered users found."
        )


def logout_user():

    provider = st.session_state.get(
        "auth_provider",
        "email"
    )

    if provider == "google":

        try:

            st.logout()

        except Exception:

            pass

    st.session_state["logged_in"] = False

    st.session_state["current_user"] = None

    st.session_state["auth_provider"] = "email"

    st.session_state["google_login_processed"] = False

    st.session_state["auth_view"] = "welcome"

    st.session_state["movie_results"] = []

    st.session_state["favorite_movies"] = []

    st.session_state["ai_response"] = ""

    st.session_state["saved_movie_preferences"] = {}

    st.session_state["searched_movie"] = None

    st.session_state["ai_search_results"] = []

    st.session_state["ai_search_query"] = ""

    st.session_state["main_navigation"] = "🏠 Home"

    st.rerun()
    # ==================================================
# LOGIN AND SIGNUP PAGE
# ==================================================

def authentication_page(mode):

    st.markdown("""
    <div style="text-align:center;padding:20px;">
      <h1 style="font-size:42px;background:linear-gradient(90deg,#FF3045,#A855F7);
      -webkit-background-clip:text;-webkit-text-fill-color:transparent;">🎬 CINEMATE AI</h1>
      <p style="color:#B7BBCB;">YOUR PERSONAL CINEMA UNIVERSE</p>
    </div>""", unsafe_allow_html=True)

    _, col, _ = st.columns([1, 1.5, 1])

    with col:

        with st.container(border=True):

            if mode == "login":

                st.subheader("🔐 Welcome Back!")

                with st.form("login_form"):

                    email = st.text_input(
                        "Email Address",
                        placeholder="Enter your email"
                    )

                    password = st.text_input(
                        "Password",
                        type="password",
                        placeholder="Enter your password"
                    )

                    submit = st.form_submit_button(
                        "LOGIN TO CINEMATE",
                        use_container_width=True
                    )

                if submit:

                    if not email.strip() or not password:

                        st.warning(
                            "Please enter email and password."
                        )

                    else:

                        success, user = login_user(
                            email.strip(),
                            password
                        )

                        if success:

                            st.session_state["logged_in"] = True

                            st.session_state["current_user"] = user

                            st.session_state["auth_provider"] = "email"

                            st.session_state["auth_view"] = "welcome"

                            st.session_state["favorite_movies"] = get_user_favorites(
                                user["id"]
                            )

                            st.success("Login Successful!")

                            st.rerun()

                        else:

                            st.error(
                                "Invalid email or password."
                            )

            else:

                st.subheader("✨ Create Your Account")

                with st.form("signup_form"):

                    full_name = st.text_input(
                        "Full Name",
                        placeholder="Enter your full name"
                    )

                    email = st.text_input(
                        "Email Address",
                        placeholder="Enter your email"
                    )

                    password = st.text_input(
                        "Password",
                        type="password",
                        placeholder="Minimum 8 characters"
                    )

                    confirm_password = st.text_input(
                        "Confirm Password",
                        type="password",
                        placeholder="Re-enter your password"
                    )

                    submit = st.form_submit_button(
                        "CREATE ACCOUNT",
                        use_container_width=True
                    )

                if submit:

                    if not all([
                        full_name.strip(),
                        email.strip(),
                        password,
                        confirm_password
                    ]):

                        st.warning("Please fill all fields.")

                    elif password != confirm_password:

                        st.error("Passwords do not match.")

                    else:

                        success, message = register_user(
                            full_name.strip(),
                            email.strip(),
                            password
                        )

                        if success:

                            st.success(
                                "Account created successfully! Please Login."
                            )

                            st.session_state["auth_view"] = "login"

                            st.rerun()

                        else:

                            st.error(message)

            google_login_button()

            st.divider()

            if st.button(
                "⬅️ BACK TO WELCOME PAGE",
                use_container_width=True
            ):

                st.session_state["auth_view"] = "welcome"

                st.rerun()


# ==================================================
# NOW PLAYING AUTO SLIDER
# ==================================================

def show_latest_movies():

    st.markdown("## 🎬 NOW PLAYING IN INDIA")

    st.caption(
        "Discover the latest theatrical movie releases."
    )

    try:

        latest_movies = get_latest_movies()

    except Exception as error:

        st.warning(
            f"Unable to load latest movies: {error}"
        )

        return

    if not latest_movies:

        st.info(
            "Latest movies are currently unavailable."
        )

        return

    latest_movies = [
        m for m in latest_movies
        if m.get("backdrop") or m.get("poster")
    ]

    if not latest_movies:

        st.info(
            "Movie images are currently unavailable."
        )

        return

    original_movies = latest_movies.copy()

    while len(latest_movies) < 5:

        latest_movies.append(
            original_movies[
                len(latest_movies) % len(original_movies)
            ]
        )

    latest_movies = latest_movies[:5]

    slides = ""

    for movie in latest_movies:

        image = html.escape(
            str(
                movie.get("backdrop")
                or movie.get("poster")
            ),
            quote=True
        )

        title = html.escape(
            str(movie.get("title") or "Latest Movie")
        )

        overview = html.escape(
            str(
                movie.get("overview")
                or "Discover this movie."
            )
        )

        rating = movie.get("rating")

        rating_text = (
            f"⭐ TMDB Rating: {float(rating):.1f}/10"
            if rating is not None
            else "⭐ Rating unavailable"
        )

        release_date = html.escape(
            str(
                movie.get("release_date")
                or "Not Available"
            )
        )

        slide = """
        <div class="movie-slide"
        style="background-image:linear-gradient(90deg,rgba(0,0,0,.95),rgba(0,0,0,.2)),url('__IMAGE__');">

          <div class="movie-overlay">

            <div class="movie-label">
                ✦ NOW PLAYING IN CINEMAS
            </div>

            <h1>__TITLE__</h1>

            <div class="movie-rating">
                __RATING__
            </div>

            <div class="movie-date">
                📅 Release Date: __DATE__
            </div>

            <p class="movie-overview">
                __OVERVIEW__
            </p>

          </div>

        </div>
        """

        slides += (
            slide.replace("__IMAGE__", image)
            .replace("__TITLE__", title)
            .replace("__RATING__", html.escape(rating_text))
            .replace("__DATE__", release_date)
            .replace("__OVERVIEW__", overview[:300])
        )

    slider_html = """
    <!DOCTYPE html>
    <html>
    <head>

    <style>

    * {
        box-sizing:border-box;
    }

    body {
        margin:0;
        padding:0;
        background:transparent;
        font-family:Arial,sans-serif;
    }

    .latest-slider {
        width:100%;
        height:420px;
        overflow:hidden;
        position:relative;
        border-radius:18px;
        background:#11121a;
        border:1px solid #393b50;
    }

    .slider-track {
        display:flex;
        width:500%;
        height:100%;
        animation:movieSlide 35s infinite;
    }

    .movie-slide {
        width:20%;
        height:100%;
        flex-shrink:0;
        background-size:cover;
        background-position:center;
        position:relative;
    }

    .movie-overlay {
        position:absolute;
        inset:0;
        padding:35px;
        display:flex;
        flex-direction:column;
        justify-content:flex-end;
        background:linear-gradient(
            0deg,
            rgba(0,0,0,.95),
            rgba(0,0,0,.1)
        );
    }

    .movie-label {
        color:#ff3045;
        font-size:13px;
        font-weight:bold;
        letter-spacing:3px;
        margin-bottom:12px;
    }

    .movie-overlay h1 {
        color:white;
        font-size:38px;
        font-weight:900;
        margin:0 0 12px;
    }

    .movie-rating {
        color:#ffd166;
        font-size:17px;
        font-weight:bold;
        margin-bottom:10px;
    }

    .movie-date {
        color:white;
        font-size:14px;
        margin-bottom:12px;
    }

    .movie-overview {
        color:#eee;
        font-size:14px;
        line-height:1.6;
        max-width:650px;
        margin:0;
    }

    @keyframes movieSlide {

        0%,16% {
            transform:translateX(0);
        }

        20%,36% {
            transform:translateX(-20%);
        }

        40%,56% {
            transform:translateX(-40%);
        }

        60%,76% {
            transform:translateX(-60%);
        }

        80%,96% {
            transform:translateX(-80%);
        }

        100% {
            transform:translateX(0);
        }

    }

    @media(max-width:600px) {

        .latest-slider {
            height:350px;
        }

        .movie-overlay {
            padding:18px;
        }

        .movie-overlay h1 {
            font-size:25px;
        }

        .movie-overview {
            font-size:12px;
        }

    }

    </style>

    </head>

    <body>

    <div class="latest-slider">

        <div class="slider-track">
            __SLIDES__
        </div>

    </div>

    </body>
    </html>
    """

    components.html(
        slider_html.replace("__SLIDES__", slides),
        height=440,
        scrolling=False
    )

    st.caption(
        "🎞️ LATEST MOVIES • POWERED BY TMDB • AUTO SLIDING"
    )


# ==================================================
# WEEKLY TOP 10 POSTER CAROUSELS
# ==================================================

def show_weekly_carousel(
    section_title,
    items,
    section_key,
    subtitle=""
):

    st.markdown(f"## {section_title}")

    if subtitle:

        st.caption(subtitle)

    if not items:

        st.info(
            "This section is temporarily unavailable. Please try again later."
        )

        return

    # Normalize records so the embedded carousel has consistent fields.

    clean_items = []

    for item in items[:10]:

        if not isinstance(item, dict):

            continue

        clean_items.append({

            "title": str(
                item.get("title")
                or item.get("name")
                or "Untitled"
            ),

            "poster": str(
                item.get("poster") or ""
            ),

            "rating": item.get("rating"),

            "release_date": str(
                item.get("release_date")
                or item.get("first_air_date")
                or "Not available"
            ),

            "overview": str(
                item.get("overview")
                or "No overview is available."
            ),

            "content_type": str(
                item.get("content_type") or ""
            ),

        })

    if not clean_items:

        st.info(
            "No poster results are available right now."
        )

        return

    items_json = json.dumps(
        clean_items,
        ensure_ascii=False
    ).replace("</", "<\\/")

    carousel_html = r"""

    <!DOCTYPE html>
    <html>
    <head>

    <meta charset="utf-8">

    <style>

      * {
          box-sizing:border-box;
      }

      body {
          margin:0;
          background:transparent;
          color:#fff;
          font-family:Arial,sans-serif;
      }

      .wrap {
          position:relative;
          width:100%;
          padding:8px 2px 16px;
      }

      .controls {
          display:flex;
          justify-content:flex-end;
          gap:9px;
          margin:0 2px 12px;
      }

      button {
          cursor:pointer;
          border:1px solid #63313c;
          background:linear-gradient(120deg,#e50914,#8b5cf6);
          color:white;
          border-radius:9px;
          padding:8px 16px;
          font-size:17px;
          font-weight:700;
      }

      button:hover {
          filter:brightness(1.18);
          transform:translateY(-1px);
      }

      .track {
          display:flex;
          gap:16px;
          overflow-x:auto;
          scroll-behavior:smooth;
          scroll-snap-type:x mandatory;
          padding:8px 5px 18px;
          scrollbar-width:thin;
          scrollbar-color:#e50914 #1a1b26;
      }

      .card {
          flex:0 0 150px;
          scroll-snap-align:start;
          cursor:pointer;
          position:relative;
          transition:transform .22s ease;
          z-index:1;
      }

      .card:hover {
          transform:scale(1.055);
          z-index:3;
      }

      .poster {
          width:150px;
          height:225px;
          object-fit:cover;
          border-radius:12px;
          border:1px solid #424456;
          background:#191b28;
          box-shadow:0 8px 18px rgba(0,0,0,.25);
      }

      .no-poster {
          width:150px;
          height:225px;
          border-radius:12px;
          border:1px solid #424456;
          background:#191b28;
          display:flex;
          align-items:center;
          justify-content:center;
          text-align:center;
          color:#aaa;
          padding:12px;
      }

      .name {
          font-size:13px;
          font-weight:700;
          line-height:1.35;
          margin-top:8px;
          color:#fff;
          min-height:34px;
      }

      .rating {
          font-size:12px;
          color:#ffd166;
          margin-top:4px;
      }

      .modal {
          display:none;
          position:absolute;
          inset:0;
          background:rgba(3,4,10,.97);
          z-index:10;
          border:1px solid #414356;
          border-radius:14px;
          padding:18px;
          overflow:auto;
          box-shadow:0 10px 35px rgba(0,0,0,.5);
      }

      .modal.show {
          display:block;
      }

      .close {
          float:right;
          padding:5px 13px;
          background:#333547;
          border:1px solid #555;
      }

      .detail {
          display:grid;
          grid-template-columns:160px 1fr;
          gap:20px;
          clear:both;
          padding-top:10px;
      }

      .detail img {
          width:160px;
          max-height:240px;
          object-fit:cover;
          border-radius:10px;
      }

      .detail h2 {
          margin:0 0 10px;
          color:#fff;
          font-size:23px;
      }

      .meta {
          color:#ffd166;
          font-weight:700;
          margin:8px 0;
      }

      .overview {
          color:#d6d7df;
          line-height:1.6;
          font-size:14px;
      }

      @media(max-width:600px) {

          .card,.poster,.no-poster {
              width:125px;
          }

          .card {
              flex-basis:125px;
          }

          .poster,.no-poster {
              height:188px;
          }

          .detail {
              grid-template-columns:1fr;
          }

          .detail img {
              width:125px;
              max-height:190px;
          }

      }

    </style>

    </head>

    <body>

    <div class="wrap">

      <div class="controls">

        <button type="button" id="prev">❮</button>

        <button type="button" id="next">❯</button>

      </div>

      <div class="track" id="track"></div>

      <div class="modal" id="modal">

        <button class="close" type="button" id="close">
            ✕ CLOSE
        </button>

        <div class="detail">

          <div id="modalPoster"></div>

          <div>

            <h2 id="modalTitle"></h2>

            <div class="meta" id="modalMeta"></div>

            <div class="overview" id="modalOverview"></div>

          </div>

        </div>

      </div>

    </div>

    <script>

      const data = __ITEMS__;

      const track = document.getElementById("track");

      const modal = document.getElementById("modal");

      data.forEach((item) => {

        const card = document.createElement("div");

        card.className = "card";

        if(item.poster){

            const img = document.createElement("img");

            img.className = "poster";

            img.src = item.poster;

            img.alt = item.title;

            img.loading = "lazy";

            card.appendChild(img);

        }

        else {

            const no = document.createElement("div");

            no.className = "no-poster";

            no.textContent = "Poster not available";

            card.appendChild(no);

        }

        const title = document.createElement("div");

        title.className = "name";

        title.textContent = item.title;

        card.appendChild(title);

        const rating = document.createElement("div");

        rating.className = "rating";

        rating.textContent =
            (item.rating !== null &&
             item.rating !== undefined &&
             item.rating !== "")
            ? "⭐ " + Number(item.rating).toFixed(1) + "/10"
            : "⭐ Rating unavailable";

        card.appendChild(rating);

        card.addEventListener("click", () => {

          document.getElementById("modalTitle").textContent =
              item.title;

          const ratingText =
              (item.rating !== null &&
               item.rating !== undefined &&
               item.rating !== "")
              ? "⭐ " + Number(item.rating).toFixed(1) + "/10"
              : "Rating unavailable";

          document.getElementById("modalMeta").textContent =
              ratingText + "  •  📅 " + item.release_date;

          document.getElementById("modalOverview").textContent =
              item.overview;

          const p = document.getElementById("modalPoster");

          p.replaceChildren();

          if(item.poster){

              const img = document.createElement("img");

              img.src = item.poster;

              img.alt = item.title;

              p.appendChild(img);

          }

          else {

              const no = document.createElement("div");

              no.className = "no-poster";

              no.textContent = "Poster not available";

              p.appendChild(no);

          }

          modal.classList.add("show");

        });

        track.appendChild(card);

      });

      document.getElementById("prev").addEventListener(
          "click",
          () => track.scrollBy({
              left:-550,
              behavior:"smooth"
          })
      );

      document.getElementById("next").addEventListener(
          "click",
          () => track.scrollBy({
              left:550,
              behavior:"smooth"
          })
      );

      document.getElementById("close").addEventListener(
          "click",
          () => modal.classList.remove("show")
      );

    </script>

    </body>
    </html>

    """

    carousel_html = carousel_html.replace(
        "__ITEMS__",
        items_json
    )

    components.html(
        carousel_html,
        height=410,
        scrolling=False
    )
    # ==================================================
# INITIALIZE DATABASE
# ==================================================

init_db()
process_google_login()


# ==================================================
# WELCOME PAGE AND AUTHENTICATION ROUTER
# ==================================================

if not st.session_state["logged_in"]:

    mode = st.session_state["auth_view"]

    if mode == "welcome":

        st.markdown(
            '<div class="brand-name" style="text-align:center;">🎬 CINEMATE AI</div>',
            unsafe_allow_html=True
        )

        st.markdown(
            "<h3 style='text-align:center;'>YOUR PERSONAL CINEMA UNIVERSE</h3>",
            unsafe_allow_html=True
        )

        st.write("")

        show_latest_movies()

        st.divider()

        st.markdown(
            "<h1 style='text-align:center;'>Discover. Explore. Experience.</h1>",
            unsafe_allow_html=True
        )

        st.markdown(
            "<p style='text-align:center;'>Discover incredible stories, explore different worlds and find movies that perfectly match your mood.</p>",
            unsafe_allow_html=True
        )

        st.write("")

        col1, col2 = st.columns(2)

        with col1:

            if st.button(
                "✨ CREATE ACCOUNT",
                use_container_width=True
            ):

                st.session_state["auth_view"] = "signup"

                st.rerun()

        with col2:

            if st.button(
                "🔐 LOGIN",
                use_container_width=True
            ):

                st.session_state["auth_view"] = "login"

                st.rerun()

        google_login_button()

        st.caption(
            "By signing in, you agree that CINEMATE AI stores your name, email, account creation date and login activity for account management and security."
        )

        st.divider()

        st.markdown("## ✦ EXPLORE CINEMATE AI")

        c1, c2, c3 = st.columns(3)

        with c1:

            with st.container(border=True):

                st.markdown("## 🎯")

                st.subheader("AI Recommendations")

                st.write(
                    "Discover movies selected according to your interests and preferences."
                )

        with c2:

            with st.container(border=True):

                st.markdown("## 🌍")

                st.subheader("Multilingual Experience")

                st.write(
                    "Explore AI movie recommendations in your preferred language."
                )

        with c3:

            with st.container(border=True):

                st.markdown("## 💭")

                st.subheader("Mood Discovery")

                st.write(
                    "Find the perfect movie for your mood and enjoy every moment."
                )

        st.markdown(
            '<div class="custom-footer">CINEMATE AI | WHERE EVERY STORY MATTERS</div>',
            unsafe_allow_html=True
        )

        st.stop()

    elif mode == "login":

        authentication_page("login")

        st.stop()

    elif mode == "signup":

        authentication_page("signup")

        st.stop()

    else:

        st.session_state["auth_view"] = "welcome"

        st.rerun()


# ==================================================
# SIDEBAR
# ==================================================

with st.sidebar:

    st.markdown(
        '<div class="brand-name" style="font-size:27px;">🎬 CINEMATE AI</div>',
        unsafe_allow_html=True
    )

    st.caption("YOUR PERSONAL CINEMA UNIVERSE")

    st.divider()

    current_user = st.session_state["current_user"]

    if current_user:

        st.markdown("### 👤 MY ACCOUNT")

        st.write(f"Welcome, {current_user['full_name']}")

        st.caption(current_user["email"])

        if st.button(
            "🚪 LOGOUT",
            use_container_width=True,
            key="sidebar_logout"
        ):

            logout_user()

    st.divider()

    st.markdown("### ✦ EXPLORE")

    st.write("🏠 Home")

    st.write("🍿 Movie Concierge")

    st.write("🔎 AI Search")

    st.write("❤️ Favorites")

    st.divider()

    st.caption("DISCOVER YOUR NEXT STORY")

    st.caption("VERSION 2.0")


# ==================================================
# BRAND HEADER
# ==================================================

col1, col2, col3 = st.columns([3, 1, 1])

with col1:

    st.markdown(
        '<div class="brand-name">🎬 CINEMATE AI</div>',
        unsafe_allow_html=True
    )

    st.caption("DISCOVER • EXPERIENCE • ENJOY")

with col2:

    st.metric(
        "MY COLLECTION",
        len(st.session_state["favorite_movies"])
    )

with col3:

    if st.button(
        "🚪 LOGOUT",
        use_container_width=True,
        key="header_logout"
    ):

        logout_user()

st.divider()


# ==================================================
# NAVIGATION
# ==================================================

navigation_options = [
    "🏠 Home",
    "🍿 Movie Concierge",
    "🔎 AI Search",
    "❤️ Favorites"
]

if is_admin():

    navigation_options.append("🛡️ Admin Dashboard")

page = st.radio(
    "MAIN NAVIGATION",
    navigation_options,
    horizontal=True,
    label_visibility="collapsed",
    key="main_navigation",
)


# ==================================================
# MOVIE DISPLAY FUNCTION
# ==================================================

def display_movie(movie, explanation=None):

    if not movie:

        st.warning("Content details not found.")

        return

    col1, col2 = st.columns([1, 2])

    with col1:

        if movie.get("poster"):

            st.image(
                movie["poster"],
                use_container_width=True
            )

        else:

            st.info("Poster not available")

    with col2:

        st.markdown(
            f"## 🎬 {movie.get('title', 'Unknown')}"
        )

        if movie.get("content_type"):

            st.caption(
                f"CONTENT TYPE: {movie['content_type']}"
            )

        if movie.get("rating") is not None:

            st.markdown(
                f"⭐ **TMDB Rating:** {movie['rating']}/10"
            )

        if movie.get("imdb_rating") and movie.get("imdb_rating") != "Not Available":

            st.write(
                f"⭐ IMDb Rating: {movie['imdb_rating']}/10"
            )

        if movie.get("release_date"):

            st.write(
                f"📅 Release Date: {movie['release_date']}"
            )

        if movie.get("first_air_date"):

            st.write(
                f"📅 First Air Date: {movie['first_air_date']}"
            )

        if movie.get("genres"):

            genres = movie["genres"]

            if isinstance(genres, list):

                genres = ", ".join(map(str, genres))

            st.write(
                f"🎭 Genres: {genres}"
            )

        if movie.get("runtime"):

            st.write(
                f"⏱️ Runtime: {movie['runtime']}"
            )

        if movie.get("number_of_seasons"):

            st.write(
                f"📺 Seasons: {movie['number_of_seasons']}"
            )

        if movie.get("number_of_episodes"):

            st.write(
                f"🎞️ Episodes: {movie['number_of_episodes']}"
            )

        if movie.get("language"):

            st.write(
                f"🌐 Language: {movie['language']}"
            )

        if movie.get("overview"):

            st.markdown("### 📝 Overview")

            st.write(movie["overview"])

        if explanation:

            st.markdown("### ✦ Why AI Recommended This")

            st.info(explanation)

        if movie.get("trailer"):

            st.link_button(
                "▶️ WATCH OFFICIAL TRAILER",
                movie["trailer"]
            )

    extra_fields = {

        "tagline": "Tagline",

        "status": "Status",

        "budget": "Budget",

        "revenue": "Revenue",

        "vote_count": "Vote Count",

        "imdb_id": "IMDb ID",

        "director": "Director",

        "cast": "Cast",

        "creators": "Creators",

        "music_director": "Music Director",

        "producers": "Producers",

        "writers": "Writers",

        "production_companies": "Production Companies",

        "homepage": "Official Website",

    }

    available_extra = [
        (label, movie.get(key))
        for key, label in extra_fields.items()
        if movie.get(key)
    ]

    if available_extra:

        with st.expander("📋 ADDITIONAL CONTENT INFORMATION"):

            for label, value in available_extra:

                if isinstance(value, list):

                    value = ", ".join(map(str, value))

                st.write(f"**{label}:** {value}")
               # ==================================================
# AI RESPONSE PARSER
# ==================================================

def extract_recommendations(ai_text):

    if not ai_text:
        return []

    cleaned = str(ai_text).strip()

    cleaned = re.sub(
        r"^```(?:json)?\s*",
        "",
        cleaned,
        flags=re.IGNORECASE
    )

    cleaned = re.sub(r"\s*```$", "", cleaned)

    try:

        data = json.loads(cleaned)

    except json.JSONDecodeError:

        try:

            start, end = cleaned.find("{"), cleaned.rfind("}")

            if start == -1 or end == -1:
                return []

            data = json.loads(cleaned[start:end + 1])

        except (json.JSONDecodeError, ValueError):

            return []

    if not isinstance(data, dict):
        return []

    recommendations = data.get("recommendations", [])

    if not isinstance(recommendations, list):
        return []

    results, seen = [], set()

    for item in recommendations:

        if not isinstance(item, dict):
            continue

        title = item.get("title") or ""

        if not isinstance(title, str):
            continue

        title = title.strip()

        if not title or title.lower() in seen:
            continue

        seen.add(title.lower())

        results.append({

            "title": title,

            "release_year": str(
                item.get("release_year", "")
            ),

            "content_type": str(
                item.get("content_type", "")
            ),

            "language": str(
                item.get("language", "")
            ),

            "genre": str(
                item.get("genre", "")
            ),

            "rating": str(
                item.get("rating", "")
            ),

            "explanation": str(
                item.get("why_watch")
                or item.get("explanation")
                or "Recommended by CINEMATE AI."
            ),

            "streaming_guidance": str(
                item.get("streaming_guidance", "")
            ),

        })

        if len(results) >= 10:
            break

    return results


def normalize_content_type(content_type):

    if not content_type:
        return None

    value = str(content_type).strip().lower()

    if value in ["movie", "movies", "film", "films", "cinema"]:
        return "Movie"

    if value in [
        "tv show",
        "tv shows",
        "tv series",
        "television series",
        "television show"
    ]:
        return "TV Show"

    if value in [
        "web series",
        "web show",
        "web shows",
        "web-series"
    ]:
        return "Web Series"

    return None


# ==================================================
# HOME PAGE — WEEKLY TOP 10 SECTIONS
# ==================================================

if page == "🏠 Home":

    st.write("")

    show_latest_movies()

    st.divider()

    try:

        with st.spinner("🔥 Loading this week's top movies..."):

            weekly_movies = get_weekly_trending_movies()

    except Exception as error:

        weekly_movies = []

        st.warning(
            f"Unable to load weekly movies: {error}"
        )

    show_weekly_carousel(
        "🔥 TOP 10 MOVIES THIS WEEK",
        weekly_movies,
        "weekly_movies"
    )

    st.divider()

    try:

        with st.spinner("📺 Loading trending TV shows..."):

            weekly_tv = get_weekly_trending_tv()

    except Exception as error:

        weekly_tv = []

        st.warning(
            f"Unable to load TV shows: {error}"
        )

    show_weekly_carousel(
        "📺 TOP 10 TV SHOWS THIS WEEK",
        weekly_tv,
        "weekly_tv"
    )

    st.divider()

    try:

        with st.spinner("🎭 Loading popular web and streaming series..."):

            popular_series = get_weekly_trending_series()

    except Exception as error:

        popular_series = []

        st.warning(
            f"Unable to load popular series: {error}"
        )

    show_weekly_carousel(
        "🎭 TOP 10 POPULAR WEB SERIES",
        popular_series,
        "popular_series",
        "Popular TV and streaming series. Availability and classification may vary by region."
    )

    st.divider()

    st.markdown(
        '<div class="custom-footer">CINEMATE AI | WHERE EVERY STORY MATTERS</div>',
        unsafe_allow_html=True
    )


# ==================================================
# AI SEARCH PAGE
# ==================================================

elif page == "🔎 AI Search":

    st.title("🔎 CINEMATE AI SEARCH")

    st.caption(
        "Search movies, TV shows and web series using AI."
    )

    st.markdown("""
    <div style="background:linear-gradient(120deg,#191B28,#271522);padding:20px;border-radius:15px;border:1px solid #393B50;margin-bottom:20px;">
      <h3>🎬 DISCOVER EXACTLY WHAT YOU SEARCH</h3>
      <p>CINEMATE AI understands your search and finds matching movies, TV shows and web series.</p>
    </div>
    """, unsafe_allow_html=True)

    with st.container(border=True):

        st.markdown("### 🔍 WHAT ARE YOU LOOKING FOR?")

        search_query = st.text_input(
            "SEARCH CONTENT",
            placeholder="Example: Action Movies, Korean Web Series, Comedy TV Shows, Stranger Things...",
            key="ai_search_input"
        )

        search_button = st.button(
            "✨ SEARCH WITH AI",
            use_container_width=True,
            key="ai_search_button"
        )

    if search_button:

        if not search_query.strip():

            st.warning("Please enter something to search.")

        else:

            st.session_state["ai_search_query"] = search_query.strip()

            st.session_state["ai_search_results"] = []

            preferences = {

                "search_query": search_query.strip(),

                "content_language": "Any Language",

                "genre": [],

                "mood": "",

                "communication_language": "English",

            }

            with st.spinner(
                "🤖 CINEMATE AI IS UNDERSTANDING YOUR SEARCH..."
            ):

                try:

                    ai_response = get_movie_recommendations(
                        preferences
                    )

                    if not ai_response:

                        st.error("AI returned an empty response.")

                    elif any(error in str(ai_response) for error in [
                        "Error:",
                        "API Error:",
                        "Network Error:",
                        "Unexpected Error:",
                        "OpenRouter API Error:",
                        "OpenRouter HTTP Error:"
                    ]):

                        st.error(ai_response)

                    else:

                        recommendations = extract_recommendations(
                            ai_response
                        )

                        if not recommendations:

                            st.error(
                                "Unable to understand AI recommendations."
                            )

                            with st.expander("View AI Response"):

                                st.code(ai_response)

                        else:

                            with st.spinner(
                                "🎬 VERIFYING CONTENT WITH TMDB..."
                            ):

                                for item in recommendations:

                                    try:

                                        content_type = normalize_content_type(
                                            item.get("content_type")
                                        )

                                        year = item.get("release_year")

                                        try:

                                            year = (
                                                int(str(year)[:4])
                                                if year else None
                                            )

                                        except (ValueError, TypeError):

                                            year = None

                                        content = search_content(
                                            item["title"],
                                            content_type=content_type,
                                            year=year
                                        )

                                        if not content:
                                            continue

                                        existing_ids = [
                                            str(
                                                r["content"].get("id")
                                            )
                                            for r in st.session_state[
                                                "ai_search_results"
                                            ]
                                        ]

                                        if str(content.get("id")) in existing_ids:
                                            continue

                                        st.session_state[
                                            "ai_search_results"
                                        ].append({

                                            "content": content,

                                            "explanation": item["explanation"],

                                            "streaming_guidance": item[
                                                "streaming_guidance"
                                            ],

                                        })

                                    except Exception as error:

                                        st.warning(
                                            f"Unable to fetch {item['title']}: {error}"
                                        )

                            if st.session_state["ai_search_results"]:

                                st.success(
                                    "🎉 SEARCH COMPLETED SUCCESSFULLY!"
                                )

                            else:

                                st.warning(
                                    "No matching content found on TMDB. Try another search."
                                )

                except Exception as error:

                    st.error(
                        f"AI Search Error: {error}"
                    )

    results = st.session_state["ai_search_results"]

    if results:

        st.divider()

        st.markdown(
            f"## ✦ RESULTS FOR: {st.session_state['ai_search_query']}"
        )

        st.caption(
            f"{len(results)} matching results found."
        )

        for index, item in enumerate(results, start=1):

            content = item["content"]

            with st.container(border=True):

                st.subheader(f"🎬 RESULT {index}")

                display_movie(
                    content,
                    item["explanation"]
                )

                if item.get("streaming_guidance"):

                    st.info(
                        "📺 Streaming Guidance: "
                        + item["streaming_guidance"]
                    )

                movie_id = content.get("id")

                already_saved = any(
                    str(saved.get("movie", {}).get("id"))
                    == str(movie_id)
                    for saved in st.session_state["favorite_movies"]
                )

                if already_saved:

                    st.success("❤️ Already in Favorites")

                elif st.button(
                    "❤️ SAVE TO FAVORITES",
                    key=f"ai_favorite_{movie_id}_{index}"
                ):

                    user = st.session_state["current_user"]

                    success, message = add_favorite(
                        user["id"],
                        content,
                        item["explanation"]
                    )

                    if success:

                        refresh_favorites()

                        st.success(
                            "❤️ Saved to your Favorites!"
                        )

                    else:

                        st.error(message)

                    st.rerun()


# ==================================================
# MOVIE CONCIERGE PAGE
# ==================================================

elif page == "🍿 Movie Concierge":

    st.title("🍿 AI MOVIE CONCIERGE")

    st.caption(
        "Tell us what you love. Let AI discover your next movie."
    )

    with st.form("movie_preferences_form"):

        with st.container(border=True):

            st.markdown("### 🎬 01 — MOVIE LANGUAGE")

            content_language = st.selectbox(
                "Choose Movie Language",
                [
                    "Any Language",
                    "Hindi",
                    "English",
                    "Marathi",
                    "Korean",
                    "Japanese",
                    "Spanish",
                    "French"
                ]
            )

        with st.container(border=True):

            st.markdown("### 🎨 02 — SELECT GENRES")

            genre = st.multiselect(
                "Choose your favourite genres",
                [
                    "Action",
                    "Comedy",
                    "Romance",
                    "Thriller",
                    "Horror",
                    "Drama",
                    "Sci-Fi",
                    "Adventure",
                    "Mystery",
                    "Fantasy",
                    "Animation"
                ]
            )

        with st.container(border=True):

            st.markdown("### 💭 03 — DESCRIBE YOUR MOOD")

            mood = st.text_area(
                "What kind of movie do you want?",
                placeholder="Example: I want an exciting movie with amazing visuals and a great story...",
                height=120
            )

        with st.container(border=True):

            st.markdown("### 🌍 04 — AI RESPONSE LANGUAGE")

            communication_language = st.selectbox(
                "Choose AI response language",
                [
                    "English",
                    "Hindi",
                    "Marathi"
                ]
            )

        submit = st.form_submit_button(
            "✨ FIND MY PERFECT MOVIES",
            use_container_width=True
        )

    if submit:

        if not genre and not mood.strip():

            st.warning(
                "Please select a genre or describe your mood."
            )

        else:

            preferences = {

                "content_type": "Movie",

                "content_language": content_language,

                "genre": genre,

                "mood": mood,

                "communication_language": communication_language,

            }

            st.session_state["saved_movie_preferences"] = preferences

            st.session_state["movie_results"] = []

            st.session_state["ai_response"] = ""

            with st.spinner(
                "🤖 CINEMATE AI IS ANALYZING YOUR PREFERENCES..."
            ):

                ai_response = get_movie_recommendations(
                    preferences
                )

            if not ai_response:

                st.error("AI returned an empty response.")

            elif any(error in str(ai_response) for error in [
                "Error:",
                "API Error:",
                "Network Error:",
                "Unexpected Error:",
                "OpenRouter API Error:",
                "OpenRouter HTTP Error:"
            ]):

                st.error(ai_response)

            else:

                st.session_state["ai_response"] = ai_response

                recommendations = extract_recommendations(
                    ai_response
                )[:3]

                if not recommendations:

                    st.error(
                        "Could not extract recommendations. Check the AI response format."
                    )

                    with st.expander("View AI Response"):

                        st.code(ai_response)

                else:

                    st.success(
                        "🎉 MOVIE RECOMMENDATIONS GENERATED SUCCESSFULLY!"
                    )

                    for item in recommendations:

                        with st.spinner(
                            f"Fetching {item['title']} details..."
                        ):

                            try:

                                movie = search_movie(
                                    item["title"]
                                )

                            except Exception as error:

                                st.warning(
                                    f"Unable to fetch {item['title']}: {error}"
                                )

                                continue

                        if movie:

                            st.session_state["movie_results"].append({

                                "movie": movie,

                                "explanation": item["explanation"],

                            })

                        else:

                            st.warning(
                                f"Movie details not found for {item['title']}"
                            )

    if st.session_state["movie_results"]:

        st.divider()

        st.markdown("## ✦ YOUR AI MOVIE COLLECTION")

        for index, item in enumerate(
            st.session_state["movie_results"],
            start=1
        ):

            movie = item["movie"]

            with st.container(border=True):

                st.subheader(
                    f"🎬 RECOMMENDATION {index}"
                )

                display_movie(
                    movie,
                    item["explanation"]
                )

                movie_id = movie.get("id")

                already_saved = any(
                    str(saved.get("movie", {}).get("id"))
                    == str(movie_id)
                    for saved in st.session_state["favorite_movies"]
                )

                if already_saved:

                    st.success("❤️ Already in Favorites")

                elif st.button(
                    "❤️ SAVE TO FAVORITES",
                    key=f"favorite_{movie_id}_{index}"
                ):

                    user = st.session_state["current_user"]

                    success, message = add_favorite(
                        user["id"],
                        movie,
                        item["explanation"]
                    )

                    if success:

                        refresh_favorites()

                        st.success(
                            "❤️ Movie saved permanently to your collection!"
                        )

                    else:

                        st.error(message)

                    st.rerun()

    elif st.session_state["ai_response"]:

        st.subheader("🤖 AI RESPONSE")

        st.write(
            st.session_state["ai_response"]
        )


# ==================================================
# FAVORITES PAGE
# ==================================================

elif page == "❤️ Favorites":

    st.title("❤️ MY MOVIE COLLECTION")

    st.caption(
        "Your personally saved favourite movies."
    )

    refresh_favorites()

    favorites = st.session_state["favorite_movies"]

    if favorites:

        st.success(
            f"You have saved {len(favorites)} favourite items!"
        )

        for index, item in enumerate(favorites):

            movie = item["movie"]

            with st.container(border=True):

                st.subheader(
                    f"🎬 FAVOURITE CONTENT {index + 1}"
                )

                display_movie(
                    movie,
                    item.get("explanation")
                )

                if st.button(
                    "🗑️ REMOVE FROM FAVORITES",
                    key=f"remove_favorite_{movie.get('id')}_{index}"
                ):

                    user = st.session_state["current_user"]

                    success, message = remove_favorite(
                        user["id"],
                        movie.get("id")
                    )

                    if success:

                        refresh_favorites()

                        st.success(
                            "Content removed from your collection."
                        )

                    else:

                        st.error(message)

                    st.rerun()

    else:

        with st.container(border=True):

            st.info(
                "❤️ No favourite content yet. Go to Movie Concierge or AI Search and save your favourite content!"
            )


# ==================================================
# ADMIN DASHBOARD
# ==================================================

elif page == "🛡️ Admin Dashboard":

    if is_admin():

        show_admin_dashboard()

    else:

        st.error(
            "Access Denied. Administrator permission is required."
        )


# ==================================================
# END OF CINEMATE AI
# ================================================== 