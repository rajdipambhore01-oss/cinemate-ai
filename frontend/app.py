import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))
import streamlit as st
import re
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.ai_engine import get_movie_recommendations
from backend.movie_api import search_movie


# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="Cinemate AI",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==================================================
# SESSION STATE
# ==================================================

defaults = {
    "movie_results": [],
    "ai_response": "",
    "saved_movie_preferences": {},
    "favorite_movies": [],
    "searched_movie": None
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ==================================================
# CUSTOM CSS
# ==================================================

st.markdown("""
<style>

.stApp {
    background: linear-gradient(
        135deg, #080d1c, #111a35, #211438
    );
    color: white;
}

[data-testid="stSidebar"] {
    background: #151c38;
}

.hero-title {
    font-size: 48px;
    font-weight: 900;
    text-align: center;
    background: linear-gradient(
        90deg, #00eaff, #a970ff, #ff5da2
    );
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}

.hero-subtitle {
    text-align: center;
    color: #c4c9e8;
    font-size: 17px;
}

.feature-card {
    padding: 22px;
    border-radius: 18px;
    min-height: 145px;
    border: 1px solid rgba(255,255,255,0.15);
    margin-bottom: 15px;
    transition: 0.3s;
}

.feature-card:hover {
    transform: translateY(-5px);
}

.card-purple {
    background: linear-gradient(135deg, #512da8, #311b92);
}

.card-pink {
    background: linear-gradient(135deg, #ad1457, #6a1b4d);
}

.card-blue {
    background: linear-gradient(135deg, #0277bd, #123c75);
}

.card-orange {
    background: linear-gradient(135deg, #e65100, #9c3d16);
}

.card-green {
    background: linear-gradient(135deg, #00897b, #07564e);
}

.stButton button {
    background: linear-gradient(
        90deg, #00bcd4, #7b42d6, #e83e8c
    );
    color: white !important;
    border: none;
    border-radius: 12px;
    font-weight: bold;
    padding: 10px;
}

.stTextInput input,
.stTextArea textarea {
    background: #202846 !important;
    color: white !important;
}

label {
    color: #dce3ff !important;
}

.movie-card {
    background: linear-gradient(145deg, #172342, #291b45);
    padding: 18px;
    border-radius: 16px;
    border: 1px solid #55477d;
}

</style>
""", unsafe_allow_html=True)


# ==================================================
# SIDEBAR
# ==================================================

with st.sidebar:

    st.title("🎬 Cinemate AI")

    st.caption("Your Personal Movie Concierge")

    st.divider()

    st.subheader("✨ Features")

    st.write("🎯 Smart Movie Recommendations")
    st.write("🔎 Movie Search")
    st.write("🌍 Multiple Languages")
    st.write("🤖 AI Movie Assistant")
    st.write("❤️ Favourite Movies")

    st.divider()

    st.subheader("🛠️ Technologies")

    st.write("Python")
    st.write("Streamlit")
    st.write("OpenRouter AI")
    st.write("TMDB API")

    st.divider()

    st.caption("Version 2.0 | BCA Project")


# ==================================================
# MAIN HEADING
# ==================================================

st.markdown(
    '<div class="hero-title">🎬 CINEMATE AI</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="hero-subtitle">'
    'Discover Movies. Explore Stories. Experience AI.'
    '</div>',
    unsafe_allow_html=True
)

st.write("")


# ==================================================
# NAVIGATION
# ==================================================

page = st.radio(
    "MAIN NAVIGATION",
    [
        "🏠 Home",
        "🍿 Movie Concierge",
        "🔎 Movie Search",
        "❤️ Favorites"
    ],
    horizontal=True,
    key="main_navigation"
)

st.divider()


# ==================================================
# MOVIE DISPLAY FUNCTION
# ==================================================

def display_movie(movie, explanation=None):

    if not movie:
        st.warning("Movie details not found.")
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

        st.markdown(f"## 🎬 {movie.get('title', 'Unknown')}")

        if movie.get("rating") is not None:
            st.write(f"⭐ TMDB Rating: {movie['rating']}/10")

        if movie.get("release_date"):
            st.write(f"📅 Release Date: {movie['release_date']}")

        if movie.get("genres"):
            genres = movie["genres"]

            if isinstance(genres, list):
                genres = ", ".join(map(str, genres))

            st.write(f"🎭 Genres: {genres}")

        if movie.get("runtime"):
            st.write(f"⏱️ Runtime: {movie['runtime']} minutes")

        if movie.get("language"):
            st.write(f"🌐 Language: {movie['language']}")

        if movie.get("overview"):
            st.markdown("### 📝 Movie Overview")
            st.write(movie["overview"])

        if explanation:
            st.markdown("### 💡 Why AI Recommended This")
            st.write(explanation)

        if movie.get("trailer"):
            st.link_button(
                "▶️ Watch Official Trailer",
                movie["trailer"]
            )

    # Additional movie information

    extra_fields = {
        "tagline": "Tagline",
        "status": "Status",
        "budget": "Budget",
        "revenue": "Revenue",
        "vote_count": "Vote Count",
        "imdb_id": "IMDb ID",
        "director": "Director",
        "cast": "Cast",
        "production_companies": "Production Companies",
        "homepage": "Official Website"
    }

    available_extra = []

    for key, label in extra_fields.items():

        value = movie.get(key)

        if value:
            available_extra.append((label, value))

    if available_extra:

        st.markdown("### 📋 Additional Movie Details")

        for label, value in available_extra:

            if isinstance(value, list):
                value = ", ".join(map(str, value))

            if label == "Official Website":
                st.write(f"🌐 {label}: {value}")
            else:
                st.write(f"**{label}:** {value}")


# ==================================================
# AI RESPONSE PARSER
# ==================================================

def extract_recommendations(ai_text):

    titles = re.findall(
        r"Title:\s*(.+)",
        ai_text,
        flags=re.IGNORECASE
    )

    explanations = re.findall(
        r"Why Watch:\s*(.*?)(?=\n\s*-{3,}|\n\s*🎬\s*RECOMMENDATION|\Z)",
        ai_text,
        flags=re.IGNORECASE | re.DOTALL
    )

    results = []

    for index, title in enumerate(titles[:3]):

        explanation = (
            explanations[index].strip()
            if index < len(explanations)
            else "Recommended based on your preferences."
        )

        results.append({
            "title": title.strip(),
            "explanation": explanation
        })

    return results


# ==================================================
# HOME PAGE
# ==================================================

if page == "🏠 Home":

    st.title("🍿 Welcome to Cinemate AI!")

    st.subheader("Your Personal AI Movie Discovery Platform")

    st.write(
        "Discover amazing movies based on your mood, "
        "interests and favourite genres."
    )

    st.divider()

    st.subheader("✨ Explore Cinemate Features")

    c1, c2, c3 = st.columns(3)

    with c1:

        st.markdown("""
        <div class="feature-card card-purple">
            <h3>🎯 Smart Recommendations</h3>
            <p>Get personalized movie suggestions using AI.</p>
        </div>
        """, unsafe_allow_html=True)

    with c2:

        st.markdown("""
        <div class="feature-card card-pink">
            <h3>🌍 Multilingual AI</h3>
            <p>Explore movie recommendations in multiple languages.</p>
        </div>
        """, unsafe_allow_html=True)

    with c3:

        st.markdown("""
        <div class="feature-card card-blue">
            <h3>💭 Mood Discovery</h3>
            <p>Find movies that match your current mood.</p>
        </div>
        """, unsafe_allow_html=True)

    c4, c5 = st.columns(2)

    with c4:

        st.markdown("""
        <div class="feature-card card-orange">
            <h3>🔎 Movie Explorer</h3>
            <p>Search movies and explore their details.</p>
        </div>
        """, unsafe_allow_html=True)

    with c5:

        st.markdown("""
        <div class="feature-card card-green">
            <h3>❤️ Favourite Movies</h3>
            <p>Save and manage your favourite movies.</p>
        </div>
        """, unsafe_allow_html=True)

    st.divider()

    st.info(
        "🎬 Select Movie Concierge for AI recommendations "
        "or Movie Search to explore a particular movie."
    )


# ==================================================
# MOVIE SEARCH PAGE
# ==================================================

elif page == "🔎 Movie Search":

    st.title("🔎 Movie Search")

    st.write(
        "Search any movie and explore its available details."
    )

    movie_name = st.text_input(
        "Enter Movie Name",
        placeholder="Example: Interstellar, 3 Idiots, Inception"
    )

    if st.button(
        "🔍 Search Movie",
        use_container_width=True
    ):

        if not movie_name.strip():

            st.warning("Please enter a movie name.")

        else:

            with st.spinner("Searching movie on TMDB..."):

                try:

                    movie = search_movie(movie_name.strip())

                    st.session_state["searched_movie"] = movie

                except Exception as e:

                    st.session_state["searched_movie"] = None

                    st.error(f"Movie Search Error: {e}")

    movie = st.session_state["searched_movie"]

    if movie:

        st.divider()

        st.success("🎉 Movie Found Successfully!")

        display_movie(movie)

    elif movie is not None and movie_name:

        st.info("Search a movie to see its details.")


# ==================================================
# MOVIE CONCIERGE PAGE
# ==================================================

elif page == "🍿 Movie Concierge":

    st.title("🍿 Find Your Perfect Movie")

    st.write(
        "Fill in your preferences and let Cinemate AI "
        "recommend movies."
    )

    with st.form("movie_preferences_form"):

        st.subheader("🎬 01 — Movie Language")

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

        st.divider()

        st.subheader("🎨 02 — Select Genres")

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

        st.divider()

        st.subheader("💭 03 — Describe Your Mood")

        mood = st.text_area(
            "What kind of movie do you want?",
            placeholder="Example: I want an exciting movie with amazing visuals...",
            height=120
        )

        st.divider()

        st.subheader("🌍 04 — AI Response Language")

        communication_language = st.selectbox(
            "Choose AI language",
            ["English", "Hindi", "Marathi"]
        )

        submit = st.form_submit_button(
            "✨ Find My Perfect Movies",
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
                "communication_language": communication_language
            }

            st.session_state["saved_movie_preferences"] = preferences
            st.session_state["movie_results"] = []
            st.session_state["ai_response"] = ""

            with st.spinner("🤖 Cinemate AI is thinking..."):

                ai_response = get_movie_recommendations(
                    preferences
                )

            if not ai_response:

                st.error("AI returned an empty response.")

            elif any(error in ai_response for error in [
                "Error:",
                "API Error:",
                "Network Error:",
                "Unexpected Error:",
                "OpenRouter API Error:",
                "AI returned an empty response"
            ]):

                st.error(ai_response)

            else:

                st.session_state["ai_response"] = ai_response

                recommendations = extract_recommendations(
                    ai_response
                )

                if not recommendations:

                    st.error(
                        "Could not extract recommendations. "
                        "Check the AI prompt format."
                    )

                    with st.expander("View AI Response"):
                        st.code(ai_response)

                else:

                    st.success(
                        "🎉 Movie Recommendations Generated Successfully!"
                    )

                    for item in recommendations:

                        with st.spinner(
                            f"Fetching {item['title']} details..."
                        ):

                            movie = search_movie(item["title"])

                        if movie:

                            st.session_state["movie_results"].append({
                                "movie": movie,
                                "explanation": item["explanation"]
                            })

                        else:

                            st.warning(
                                f"Movie details not found for {item['title']}"
                            )

    if st.session_state["movie_results"]:

        st.divider()

        st.header("🌟 Your Personalized Recommendations")

        for index, item in enumerate(
            st.session_state["movie_results"],
            start=1
        ):

            movie = item["movie"]

            st.subheader(f"🎬 Recommendation {index}")

            display_movie(
                movie,
                item["explanation"]
            )

            movie_id = movie.get("id")

            already_saved = any(
                saved.get("movie", {}).get("id") == movie_id
                for saved in st.session_state["favorite_movies"]
            )

            if already_saved:

                st.success("❤️ Already in Favorites")

            elif st.button(
                "❤️ Save to Favorites",
                key=f"favorite_{movie_id}_{index}"
            ):

                st.session_state["favorite_movies"].append({
                    "movie": movie,
                    "explanation": item["explanation"]
                })

                st.success("Movie added to Favorites!")

                st.rerun()

            st.divider()

    elif st.session_state["ai_response"]:

        st.subheader("🤖 AI Response")

        st.write(st.session_state["ai_response"])


# ==================================================
# FAVORITES PAGE
# ==================================================

elif page == "❤️ Favorites":

    st.title("❤️ My Favourite Movies")

    st.write("Your personally saved movie collection.")

    favorites = st.session_state["favorite_movies"]

    if favorites:

        st.success(
            f"You have saved {len(favorites)} favourite movies!"
        )

        for index, item in enumerate(favorites):

            movie = item["movie"]

            st.subheader(f"🎬 Favourite Movie {index + 1}")

            display_movie(
                movie,
                item["explanation"]
            )

            if st.button(
                "🗑️ Remove from Favorites",
                key=f"remove_favorite_{movie.get('id')}_{index}"
            ):

                st.session_state["favorite_movies"].pop(index)

                st.rerun()

            st.divider()

    else:

        st.info(
            "❤️ No favourite movies yet. "
            "Go to Movie Concierge and save your favourite movies!"
        )
