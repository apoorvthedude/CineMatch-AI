# CineMatch AI

A **content-based movie recommendation** web app built with **Streamlit**. Pick a film, get five similar titles with posters from [The Movie Database (TMDB)](https://www.themoviedb.org/) API.

Offline training and matrix export live in the companion **[Google Colab notebook](https://colab.research.google.com/drive/1khtMgocxteTVURqWp-JItqhhtAbGQzRF?usp=sharing)** (open the link while signed into Google). This repository hosts the **serving app** and deployment config for **Heroku**.

## Screenshot

![CineMatch AI — select a movie and get five similar titles with TMDB posters](docs/screenshot.png)

### How to add or replace the screenshot in this README

1. **Save the image** in the repo (this project uses `docs/screenshot.png`). Any common name works; keep the path consistent with the line below.
2. **Embed it in Markdown** using a *relative* path so GitHub renders it on the repo home page:

   ```markdown
   ![Short description of what the image shows](docs/screenshot.png)
   ```

3. **Commit the image and README** together:

   ```bash
   git add docs/screenshot.png README.md
   git commit -m "docs: add app screenshot"
   git push
   ```

   GitHub does not host images from your PC unless they are in the repository (or you use a URL). Avoid absolute paths like `C:\...` or `/home/...`.

---

## Features

- Browse movies via a dropdown and request **top-5 similar** recommendations.
- **Similarity search** using a precomputed matrix (no training at request time).
- **Poster images** fetched from TMDB with retries, timeouts, and graceful fallbacks if the network fails.
- **`@st.cache_data`** on poster lookups to avoid duplicate API calls during a session.

---

## Architecture

High-level view: **offline preparation** (Colab) produces artifacts; **runtime** (Streamlit on Heroku) loads them and enriches results with TMDB.

```mermaid
flowchart LR
    subgraph offline["Offline — Colab notebook"]
        D[("Movie dataset")]
        FE[Feature / similarity build]
        P1["movies.pkl"]
        P2["similarity.pkl"]
        D --> FE --> P1
        FE --> P2
    end

    subgraph runtime["Runtime — Heroku"]
        APP["Streamlit app.py"]
        P1 --> APP
        P2 --> APP
        API["TMDB API"]
        APP -->|"movie_id → poster URL"| API
    end

    U((User)) -->|"browser"| APP
```

### Request flow (recommend + posters)

```mermaid
sequenceDiagram
    participant User
    participant Streamlit as Streamlit app
    participant DF as movies.pkl DataFrame
    participant Sim as similarity matrix
    participant TMDB as TMDB API

    User->>Streamlit: Select title + Recommend
    Streamlit->>DF: Resolve movie index
    Streamlit->>Sim: Row for that index
    Streamlit->>Streamlit: Sort by similarity, skip self, take top 5
    loop For each recommendation
        Streamlit->>DF: Title + movie_id
        Streamlit->>TMDB: GET /movie/{id} (cached)
        TMDB-->>Streamlit: poster_path
        Streamlit->>User: Title + poster image
    end
```

### Data artifacts

| File | Role |
|------|------|
| `movies.pkl` | Pandas `DataFrame` with at least `title` and `movie_id` (TMDB id), aligned by row index with the similarity matrix. |
| `similarity.pkl` | Square matrix (e.g. cosine similarity between movie vectors); row `i` scores similarity to every other movie. |

The app loads both once at startup, then answers queries by **indexing** into the matrix—fast and predictable for deployment.

---

## Tech stack

| Layer | Technology |
|--------|------------|
| UI | [Streamlit](https://streamlit.io/) |
| Data | [pandas](https://pandas.pydata.org/), [NumPy](https://numpy.org/) (via pickles / similarity) |
| HTTP | [requests](https://requests.readthedocs.io/), [urllib3](https://urllib3.readthedocs.io/) retries |
| Posters | [TMDB API v3](https://developer.themoviedb.org/docs) |
| Training | Notebook on [Google Colab](https://colab.research.google.com/drive/1khtMgocxteTVURqWp-JItqhhtAbGQzRF?usp=sharing) |

---

## Project layout

```
MovieRecommendation/
├── app.py              # Streamlit UI + recommendation + TMDB poster fetch
├── docs/
│   └── screenshot.png  # README screenshot (replace to update the preview)
├── movies.pkl          # Movie metadata (gitignored if large)
├── similarity.pkl      # Precomputed similarity matrix (gitignored if large)
├── requirements.txt    # Pinned dependencies
├── Procfile            # Heroku: run setup then Streamlit
├── setup.sh            # Heroku bootstrap (install deps / Streamlit config)
└── README.md
```

---

## Local setup

**Prerequisites:** Python 3.10+ recommended.

```bash
git clone <your-repo-url>
cd MovieRecommendation
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Place `movies.pkl` and `similarity.pkl` in the project root (produce them from the Colab notebook if you do not have them yet).

```bash
streamlit run app.py
```

Open the URL Streamlit prints (usually `http://localhost:8501`).

---

## Deploying to Heroku

1. **Commit** `requirements.txt`, `Procfile`, `app.py`, and your `.pkl` files (or fetch them at build time if you prefer not to store binaries in git).
2. **`Procfile`** runs `setup.sh` then Streamlit. Ensure `setup.sh`:
   - Installs dependencies if your buildpack does not run `pip install -r requirements.txt` automatically, and/or
   - Writes Streamlit config so the server binds to **`0.0.0.0`** and uses **`$PORT`** (Heroku’s dynamic port).

Example run command pattern (adjust to match your `setup.sh`):

```bash
streamlit run app.py --server.port=$PORT --server.address=0.0.0.0
```

3. **Config vars:** Prefer storing your TMDB API key in Heroku **Config Vars** (e.g. `TMDB_API_KEY`) and reading it in `app.py` instead of hardcoding. Rotate any key that was committed in plain text.

4. **Slug size:** Large pickle files can push the slug over limits; consider [Git LFS](https://git-lfs.com/) or hosting artifacts externally if needed.

---

## Environment variables (recommended)

| Variable | Purpose |
|----------|---------|
| `TMDB_API_KEY` | TMDB API key for poster metadata (replace inline default in `app.py` for production). |

---

## Acknowledgments

- [The Movie Database (TMDB)](https://www.themoviedb.org/) for movie metadata and images.  
- Training and experimentation workflow documented in the **[Colab notebook](https://colab.research.google.com/drive/1khtMgocxteTVURqWp-JItqhhtAbGQzRF?usp=sharing)**.

---

## License

Add a `LICENSE` file in the repository if you want to specify terms (e.g. MIT).
