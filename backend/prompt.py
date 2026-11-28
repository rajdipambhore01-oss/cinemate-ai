def create_movie_prompt(preferences):

    # Get User Preferences
    content_type = preferences.get("content_type", "Movie")

    genres = preferences.get(
        "genre",
        preferences.get("genres", [])
    )

    if genres:
        genres = ", ".join(genres) if isinstance(genres, list) else genres
    else:
        genres = "Any Genre"

    content_language = preferences.get(
        "content_language", "Any Language"
    )

    mood = preferences.get("mood", "No specific mood")

    response_language = preferences.get(
        "communication_language",
        preferences.get("response_language", "English")
    )

    prompt = f"""
You are Cinemate AI, an intelligent multilingual
Movie and TV Show Recommendation Assistant.

USER PREFERENCES:

Content Type: {content_type}
Preferred Genres: {genres}
Content Language: {content_language}
User Mood: {mood}
Response Language: {response_language}

YOUR TASK:

Recommend exactly 3 real movies or TV shows.

IMPORTANT RULES:

1. Respect the selected content type.
2. Match the selected genres and mood.
3. Respect the selected content language.
4. Respond entirely in {response_language}.
5. Recommend real titles only.
6. Never invent movie information.
7. Give a personalized explanation.
8. Return exactly 3 recommendations.

OUTPUT FORMAT:

🎬 RECOMMENDATION 1

Title: [Exact official title]
Year: [Release year]
Type: [Movie or TV Show]
Language: [Original language]
Genre: [Genres]
Why Watch: [Personalized explanation]

--------------------------------

🎬 RECOMMENDATION 2

Title: [Exact official title]
Year: [Release year]
Type: [Movie or TV Show]
Language: [Original language]
Genre: [Genres]
Why Watch: [Personalized explanation]

--------------------------------

🎬 RECOMMENDATION 3

Title: [Exact official title]
Year: [Release year]
Type: [Movie or TV Show]
Language: [Original language]
Genre: [Genres]
Why Watch: [Personalized explanation]

Return only the 3 recommendations.
Do not add unrelated information.
"""

    return prompt