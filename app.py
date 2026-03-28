import pickle

import requests
import streamlit as st
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

st.title("Movie Recommender")

movies_df = pickle.load(open("movies.pkl", "rb"))
similarity = pickle.load(open("similarity.pkl", "rb"))

title_options = movies_df["title"].tolist()

TMDB_API_KEY = "8265bd1679663a7ea12ac168da84d2e8"
TMDB_TIMEOUT = (5, 20)


def _tmdb_session():
    retry = Retry(
        total=5,
        connect=5,
        read=5,
        backoff_factor=0.5,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET",),
    )
    adapter = HTTPAdapter(max_retries=retry)
    session = requests.Session()
    session.mount("https://", adapter)
    return session


_tmdb = _tmdb_session()

@st.cache_data
def fetch_Movie_Poster(movie_id):
    url = (
        f"https://api.themoviedb.org/3/movie/{movie_id}"
        f"?api_key={TMDB_API_KEY}&language=en-US"
    )
    try:
        response = _tmdb.get(url, timeout=TMDB_TIMEOUT)
        response.raise_for_status()
        data = response.json()
        poster_path = data.get("poster_path")
        if not poster_path:
            return None
        return f"https://image.tmdb.org/t/p/w500/{poster_path}"
    except requests.RequestException:
        return None


def recommend_movies(movie_name):
    movie_index = movies_df[movies_df["title"] == movie_name].index[0]
    distances = similarity[movie_index]
    movies_list = sorted(
        list(enumerate(distances)), reverse=True, key=lambda x: x[1]
    )[1:6]

    recommended_movies = []
    recommended_movies_poster = []
    for i in movies_list:
        movie_id = movies_df.iloc[i[0]].movie_id

        recommended_movies.append(movies_df.iloc[i[0]].title)
        recommended_movies_poster.append(fetch_Movie_Poster(movie_id))
    return recommended_movies, recommended_movies_poster


selected_movie_name = st.selectbox("Select a movie", title_options)

if st.button("Recommend"):
    with st.spinner("Fetching recommendations..."):
        names, posters = recommend_movies(selected_movie_name)
        cols = st.columns(5)
        for col, name, poster in zip(cols, names, posters):
            with col:
                st.text(name)
                if poster:
                    st.image(poster)
                else:
                    st.caption("Poster unavailable (network or API)")
