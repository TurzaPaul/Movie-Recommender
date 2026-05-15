"""
Streamlit Movie Recommender App.

Boilerplate / starter version with in-memory sample data so the app runs
immediately. Replace the placeholder data layer with real files (e.g.
movies_complete.pkl, similarity.pkl, database.py) when ready.
"""

import streamlit as st

# ---------------------------------------------------------------------------
# Page configuration
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Movie Recommender",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
)

from __future__ import annotations

import random
from datetime import datetime
from typing import Optional


import requests
import pandas as pd
import numpy as np
import pickle
from streamlit_cookies_manager import EncryptedCookieManager

# Database functions (existing module)
from database import (
    init_db,
    register_user,
    login_user,
    get_user_by_id,
    update_profile,
    add_to_history,
    get_user_history,
    delete_from_history,
    update_rating,
    get_preferences,
    update_preferences,
    get_user_stats,
)

# ---------------------------------------------------------------------------
# Global styles (pure black background, red accent, animated dots login bg)
# ---------------------------------------------------------------------------
GLOBAL_CSS = """
<style>
    /* Pure black background, red accent */
    .stApp {
        background-color: #000000;
        color: #ffffff;
    }
    section[data-testid="stSidebar"] {
        background-color: #0a0a0a;
        border-right: 1px solid #1a1a1a;
    }
    h1, h2, h3, h4, h5, h6, p, span, label, div {
        color: #ffffff;
    }
    .stButton > button {
        background-color: #ef4444;
        color: #ffffff;
        border: none;
        border-radius: 6px;
        padding: 0.5rem 1rem;
        font-weight: 600;
        transition: background-color 0.2s ease, transform 0.1s ease;
    }
    .stButton > button:hover {
        background-color: #dc2626;
        color: #ffffff;
        transform: translateY(-1px);
    }
    .stTextInput > div > div > input,
    .stTextArea textarea,
    .stSelectbox div[data-baseweb="select"] > div,
    .stMultiSelect div[data-baseweb="select"] > div {
        background-color: #111111 !important;
        color: #ffffff !important;
        border: 1px solid #2a2a2a !important;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        border-bottom: 1px solid #1a1a1a;
    }
    .stTabs [data-baseweb="tab"] {
        background-color: transparent;
        color: #cfcfcf;
        padding: 10px 18px;
        border-radius: 6px 6px 0 0;
    }
    .stTabs [aria-selected="true"] {
        background-color: #ef4444 !important;
        color: #ffffff !important;
    }

    /* Movie card */
    .movie-card {
        background-color: #0a0a0a;
        border: 1px solid #1a1a1a;
        border-radius: 10px;
        padding: 10px;
        margin-bottom: 14px;
    }
    .movie-card img {
        border-radius: 6px;
        width: 100%;
        display: block;
    }
    .movie-title {
        font-weight: 700;
        font-size: 0.95rem;
        margin: 8px 0 4px 0;
        color: #ffffff;
    }
    .movie-meta {
        font-size: 0.8rem;
        color: #a3a3a3;
        margin-bottom: 6px;
    }
    .genre-pill {
        display: inline-block;
        background-color: rgba(239, 68, 68, 0.15);
        color: #ef4444;
        font-size: 0.7rem;
        padding: 2px 8px;
        border-radius: 999px;
        margin: 2px 4px 2px 0;
    }
    .stat-card {
        background-color: #0a0a0a;
        border: 1px solid #1a1a1a;
        border-radius: 10px;
        padding: 18px;
        text-align: center;
    }
    .stat-number {
        color: #ef4444;
        font-size: 2rem;
        font-weight: 700;
    }
    .stat-label {
        color: #a3a3a3;
        font-size: 0.85rem;
        text-transform: uppercase;
        letter-spacing: 0.06em;
    }

    /* Floating animated dots background for login page */
    .dots-bg {
        position: fixed;
        top: 0; left: 0; right: 0; bottom: 0;
        pointer-events: none;
        overflow: hidden;
        z-index: 0;
    }
    .dot {
        position: absolute;
        bottom: -20px;
        width: 10px;
        height: 10px;
        background: #ef4444;
        border-radius: 50%;
        opacity: 0.6;
        animation: floatUp linear infinite;
        box-shadow: 0 0 8px rgba(239, 68, 68, 0.7);
    }
    @keyframes floatUp {
        0%   { transform: translateY(0) translateX(0); opacity: 0; }
        10%  { opacity: 0.7; }
        50%  { transform: translateY(-50vh) translateX(20px); opacity: 0.9; }
        100% { transform: translateY(-110vh) translateX(-20px); opacity: 0; }
    }
</style>
"""
st.markdown(GLOBAL_CSS, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Sample data (placeholder)
# TODO: Replace this sample data with loading from actual movies_complete.pkl
# and similarity.pkl
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# CONFIG
# ---------------------------------------------------------------------------


GENRES = [
    "Action", "Adventure", "Animation", "Comedy", "Crime", "Documentary",
    "Drama", "Family", "Fantasy", "History", "Horror", "Music", "Mystery",
    "Romance", "Science Fiction", "TV Movie", "Thriller", "War", "Western",
]




# def _build_sample_movies() -> list[dict]:
#     movies = []
#     rng = random.Random(42)
#     for i in range(20):
#         movies.append({
#             "movie_id": SAMPLE_TMDB_IDS[i],
#             "title": SAMPLE_TITLES[i],
#             "vote_average": round(rng.uniform(6.5, 9.3), 1),
#             "release_year": rng.randint(1995, 2023),
#             "genres_list": rng.sample(GENRES, k=rng.randint(1, 3)),
#         })
#     return movies


# In-memory data
movies = _build_sample_movies()
# TODO: Replace this sample data with loading from actual movies_complete.pkl
# and similarity.pkl
similarity_matrix = np.random.rand(20, 20).astype(float)


# ---------------------------------------------------------------------------
# Database (in-memory) — simulates database.py functions
# TODO: Replace these in-memory stores with real database.py implementations
# ---------------------------------------------------------------------------
if "users_db" not in st.session_state:
    st.session_state.users_db = {}  # username -> {password, email, join_date, bio}
if "history_db" not in st.session_state:
    st.session_state.history_db = {}  # username -> list[{movie_id, title, poster, watched_at, rating}]
if "preferences_db" not in st.session_state:
    st.session_state.preferences_db = {}  # username -> list[genre]
if "auth" not in st.session_state:
    st.session_state.auth = {"logged_in": False, "username": None}
if "active_tab" not in st.session_state:
    st.session_state.active_tab = "Discover"
if "page_num" not in st.session_state:
    st.session_state.page_num = 1
if "selected_similar" not in st.session_state:
    st.session_state.selected_similar = None


def register_user(username: str, password: str, email: str) -> tuple[bool, str]:
    if not username or not password or not email:
        return False, "All fields are required."
    if username in st.session_state.users_db:
        return False, "Username already exists."
    st.session_state.users_db[username] = {
        "password": password,
        "email": email,
        "join_date": datetime.now().strftime("%Y-%m-%d"),
        "bio": "",
    }
    st.session_state.history_db[username] = []
    st.session_state.preferences_db[username] = []
    return True, "Account created. You can log in now."


def login_user(username: str, password: str) -> tuple[bool, str]:
    user = st.session_state.users_db.get(username)
    if not user:
        return False, "User not found."
    if user["password"] != password:
        return False, "Invalid password."
    st.session_state.auth = {"logged_in": True, "username": username}
    return True, "Logged in."


def logout_user() -> None:
    st.session_state.auth = {"logged_in": False, "username": None}


def add_to_history(username: str, movie: dict, poster_url: Optional[str]) -> None:
    entry = {
        "movie_id": movie["movie_id"],
        "title": movie["title"],
        "poster": poster_url,
        "watched_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "rating": 0,
    }
    history = st.session_state.history_db.setdefault(username, [])
    # avoid duplicates: bump existing entry to top
    history[:] = [h for h in history if h["movie_id"] != movie["movie_id"]]
    history.insert(0, entry)


def update_history_rating(username: str, movie_id: int, rating: int) -> None:
    for h in st.session_state.history_db.get(username, []):
        if h["movie_id"] == movie_id:
            h["rating"] = rating
            return


def delete_from_history(username: str, movie_id: int) -> None:
    history = st.session_state.history_db.get(username, [])
    st.session_state.history_db[username] = [h for h in history if h["movie_id"] != movie_id]


def update_bio(username: str, bio: str) -> None:
    if username in st.session_state.users_db:
        st.session_state.users_db[username]["bio"] = bio


def save_preferences(username: str, prefs: list[str]) -> None:
    st.session_state.preferences_db[username] = prefs


# ---------------------------------------------------------------------------
# TMDB poster fetching
# ---------------------------------------------------------------------------
TMDB_API_KEY = "e089ececbb34e2f8f727df3c7aa695e4"
TMDB_BASE_URL = "https://api.themoviedb.org/3/movie"
TMDB_PAGE_URL = "https://www.themoviedb.org/movie"
POSTER_BASE = "https://image.tmdb.org/t/p/w500"
PLACEHOLDER_POSTER = "https://placehold.co/500x750/1a1a1a/ef4444?text=No+Poster"


@st.cache_data(show_spinner=False)
def fetch_poster(movie_id: int) -> Optional[str]:
    try:
        url = f"https://api.themoviedb.org/3/movie/{movie_id}?api_key={TMDB_API_KEY}"
        resp = requests.get(url, timeout=6)
        if resp.status_code != 200:
            return PLACEHOLDER_POSTER
        data = resp.json()
        poster_path = data.get("poster_path")
        if not poster_path:
            return PLACEHOLDER_POSTER
        return f"{TMDB_IMG_BASE}{poster_path}"
    except Exception:
        return PLACEHOLDER_POSTER


# ---------------------------------------------------------------------------
# Recommendation logic
# ---------------------------------------------------------------------------
def recommend(title: str, top_n: int = 6) -> list[dict]:
    try:
        idx = next(i for i, m in enumerate(movies) if m["title"] == title)
    except StopIteration:
        return []
    scores = list(enumerate(similarity_matrix[idx]))
    scores = sorted(scores, key=lambda x: x[1], reverse=True)
    recs = []
    for i, _score in scores:
        if i == idx:
            continue
        recs.append(movies[i])
        if len(recs) >= top_n:
            break
    return recs


# ---------------------------------------------------------------------------
# UI components
# ---------------------------------------------------------------------------
def render_movie_card(movie: dict, key_prefix: str) -> None:
    poster = fetch_poster(movie["movie_id"])
    tmdb_url = f"{TMDB_PAGE_BASE}/{movie['movie_id']}"
    genre_html = "".join(
        f"<span class='genre-pill'>{g}</span>" for g in movie["genres_list"]
    )
    st.markdown(
        f"""
        <div class="movie-card">
            <a href="{tmdb_url}" target="_blank">
                <img src="{poster}" alt="{movie['title']}" />
            </a>
            <div class="movie-title">{movie['title']}</div>
            <div class="movie-meta">★ {movie['vote_average']} · {movie['release_year']}</div>
            <div>{genre_html}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if st.button("Watch", key=f"{key_prefix}-watch-{movie['movie_id']}"):
        add_to_history(st.session_state.auth["username"], movie, poster)
        st.toast(f"Added '{movie['title']}' to history", icon="🎬")


def render_movie_grid(items: list[dict], key_prefix: str, columns: int = 5) -> None:
    if not items:
        st.info("No movies to show.")
        return
    for row_start in range(0, len(items), columns):
        row = items[row_start:row_start + columns]
        cols = st.columns(columns)
        for col, movie in zip(cols, row):
            with col:
                render_movie_card(movie, key_prefix=key_prefix)


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------
def page_login() -> None:
    # animated dots background
    dots = "".join(
        f"<div class='dot' style='left:{random.randint(0,100)}%;"
        f"animation-duration:{random.randint(8,22)}s;"
        f"animation-delay:{random.randint(0,12)}s;"
        f"width:{random.randint(4,12)}px;height:{random.randint(4,12)}px;"
        f"opacity:{random.uniform(0.3,0.8):.2f};'></div>"
        for _ in range(35)
    )
    st.markdown(f"<div class='dots-bg'>{dots}</div>", unsafe_allow_html=True)

    _, center, _ = st.columns([1, 2, 1])
    with center:
        st.markdown(
            "<h1 style='text-align:center;color:#ef4444;'>🎬 Movie Recommender</h1>"
            "<p style='text-align:center;color:#a3a3a3;'>"
            "Discover films you'll love.</p>",
            unsafe_allow_html=True,
        )
        login_tab, register_tab = st.tabs(["Login", "Register"])

        with login_tab:
            with st.form("login-form"):
                username = st.text_input("Username", key="login-username")
                password = st.text_input("Password", type="password", key="login-password")
                submitted = st.form_submit_button("Sign in")
                if submitted:
                    ok, msg = login_user(username, password)
                    (st.success if ok else st.error)(msg)
                    if ok:
                        st.rerun()

        with register_tab:
            with st.form("register-form"):
                r_username = st.text_input("Username", key="reg-username")
                r_email = st.text_input("Email", key="reg-email")
                r_password = st.text_input("Password", type="password", key="reg-password")
                submitted = st.form_submit_button("Create account")
                if submitted:
                    ok, msg = register_user(r_username, r_password, r_email)
                    (st.success if ok else st.error)(msg)


def page_discover() -> None:
    st.subheader("Discover")

    # --- similarity search ---
    sim_col, clear_col = st.columns([4, 1])
    with sim_col:
        chosen = st.selectbox(
            "Find similar movies",
            options=["—"] + [m["title"] for m in movies],
            index=(["—"] + [m["title"] for m in movies]).index(
                st.session_state.selected_similar
            ) if st.session_state.selected_similar in [m["title"] for m in movies] else 0,
            key="similar-select",
        )
        if chosen and chosen != "—":
            st.session_state.selected_similar = chosen
    with clear_col:
        st.write("")
        st.write("")
        if st.button("Clear", key="clear-similar"):
            st.session_state.selected_similar = None
            st.rerun()

    if st.session_state.selected_similar:
        st.markdown(f"#### Recommendations like *{st.session_state.selected_similar}*")
        recs = recommend(st.session_state.selected_similar, top_n=6)
        render_movie_grid(recs, key_prefix="rec", columns=5)
        st.divider()

    # --- genre filter + pagination ---
    genre_col, _ = st.columns([2, 4])
    with genre_col:
        genre = st.selectbox("Filter by genre", ["All"] + GENRES, key="genre-filter")

    filtered = (
        movies if genre == "All"
        else [m for m in movies if genre in m["genres_list"]]
    )

    page_size = 20
    total_pages = max(1, (len(filtered) + page_size - 1) // page_size)
    if st.session_state.page_num > total_pages:
        st.session_state.page_num = 1

    start = (st.session_state.page_num - 1) * page_size
    end = start + page_size
    render_movie_grid(filtered[start:end], key_prefix="disc", columns=5)

    nav_prev, nav_info, nav_next = st.columns([1, 2, 1])
    with nav_prev:
        if st.button("← Prev", key="prev-page", disabled=st.session_state.page_num <= 1):
            st.session_state.page_num -= 1
            st.rerun()
    with nav_info:
        st.markdown(
            f"<p style='text-align:center;color:#a3a3a3;'>"
            f"Page {st.session_state.page_num} of {total_pages}</p>",
            unsafe_allow_html=True,
        )
    with nav_next:
        if st.button("Next →", key="next-page",
                     disabled=st.session_state.page_num >= total_pages):
            st.session_state.page_num += 1
            st.rerun()


def page_profile() -> None:
    username = st.session_state.auth["username"]
    user = st.session_state.users_db.get(username, {})
    history = st.session_state.history_db.get(username, [])

    st.subheader("Profile")
    info_col, stats_col = st.columns([2, 3])

    with info_col:
        st.markdown(f"**Username:** {username}")
        st.markdown(f"**Email:** {user.get('email', '')}")
        st.markdown(f"**Joined:** {user.get('join_date', '')}")
        bio = st.text_area("Bio", value=user.get("bio", ""), key="profile-bio")
        if st.button("Save bio", key="save-bio"):
            update_bio(username, bio)
            st.success("Bio updated.")

    with stats_col:
        watched = len(history)
        rated = [h["rating"] for h in history if h["rating"] > 0]
        avg = round(sum(rated) / len(rated), 2) if rated else 0
        c1, c2 = st.columns(2)
        with c1:
            st.markdown(
                f"<div class='stat-card'><div class='stat-number'>{watched}</div>"
                f"<div class='stat-label'>Movies Watched</div></div>",
                unsafe_allow_html=True,
            )
        with c2:
            st.markdown(
                f"<div class='stat-card'><div class='stat-number'>{avg}</div>"
                f"<div class='stat-label'>Average Rating</div></div>",
                unsafe_allow_html=True,
            )


def page_history() -> None:
    username = st.session_state.auth["username"]
    history = st.session_state.history_db.get(username, [])

    st.subheader("Watch History")
    rating_filter = st.selectbox(
        "Filter by rating",
        ["All", "Unrated", "1★", "2★", "3★", "4★", "5★"],
        key="history-filter",
    )

    def keep(h: dict) -> bool:
        if rating_filter == "All":
            return True
        if rating_filter == "Unrated":
            return h["rating"] == 0
        return h["rating"] == int(rating_filter[0])

    visible = [h for h in history if keep(h)]
    if not visible:
        st.info("No history entries match this filter.")
        return

    for entry in visible:
        thumb_col, info_col, rate_col, del_col = st.columns([1, 3, 2, 1])
        with thumb_col:
            poster = entry.get("poster") or PLACEHOLDER_POSTER
            st.image(poster, width=80)
        with info_col:
            st.markdown(f"**{entry['title']}**")
            st.caption(f"Watched on {entry['watched_at']}")
        with rate_col:
            new_rating = st.select_slider(
                "Rating",
                options=[0, 1, 2, 3, 4, 5],
                value=entry["rating"],
                key=f"rate-{entry['movie_id']}",
            )
            if new_rating != entry["rating"]:
                update_history_rating(username, entry["movie_id"], new_rating)
                st.rerun()
        with del_col:
            st.write("")
            if st.button("Delete", key=f"del-{entry['movie_id']}"):
                delete_from_history(username, entry["movie_id"])
                st.rerun()
        st.divider()


def page_preferences() -> None:
    username = st.session_state.auth["username"]
    current = st.session_state.preferences_db.get(username, [])

    st.subheader("Preferences")
    st.caption("Pick your favorite genres so we can tailor recommendations.")
    selection = st.multiselect(
        "Favorite genres",
        options=GENRES,
        default=current,
        key="prefs-multiselect",
    )
    if st.button("Save preferences", key="save-prefs"):
        save_preferences(username, selection)
        st.success("Preferences saved.")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def render_sidebar() -> None:
    username = st.session_state.auth["username"]
    history_count = len(st.session_state.history_db.get(username, []))
    avatar_letter = (username or "U")[0].upper()
    with st.sidebar:
        st.markdown(
            f"""
            <div style='display:flex;align-items:center;gap:12px;
                        padding:12px;border:1px solid #1a1a1a;
                        border-radius:10px;background:#0a0a0a;'>
              <div style='width:44px;height:44px;border-radius:50%;
                          background:#ef4444;color:#fff;
                          display:flex;align-items:center;justify-content:center;
                          font-weight:700;font-size:1.1rem;'>{avatar_letter}</div>
              <div>
                <div style='font-weight:700;'>{username}</div>
                <div style='color:#a3a3a3;font-size:0.85rem;'>
                  {history_count} watched
                </div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.write("")
        if st.button("Log out", key="sidebar-logout"):
            logout_user()
            st.rerun()


def render_main_app() -> None:
    render_sidebar()
    st.markdown(
        "<h2 style='color:#ef4444;margin-bottom:0;'>🎬 Movie Recommender</h2>",
        unsafe_allow_html=True,
    )

    tabs = st.tabs(["Discover", "Profile", "History", "Preferences"])
    with tabs[0]:
        page_discover()
    with tabs[1]:
        page_profile()
    with tabs[2]:
        page_history()
    with tabs[3]:
        page_preferences()


def main() -> None:
    if not st.session_state.auth["logged_in"]:
        page_login()
    else:
        render_main_app()


if __name__ == "__main__":
    main()
