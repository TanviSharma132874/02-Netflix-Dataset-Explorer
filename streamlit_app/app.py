from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="Netflix Dataset Explorer",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Subtle styling that works in both light and dark Streamlit themes and on mobile
st.markdown(
    """
    <style>
    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2.5rem;
        max-width: 1200px;
    }
    .kpi-note {
        font-size: 0.9rem;
        opacity: 0.85;
    }
    div[data-testid="stMetric"] {
        border: 1px solid rgba(128, 128, 128, 0.22);
        border-radius: 10px;
        padding: 0.75rem 0.9rem;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 0.5rem;
        flex-wrap: wrap;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "netflix_cleaned.csv"
OUTPUTS_DIR = BASE_DIR / "outputs"

REQUIRED_COLUMNS = {
    "show_id",
    "type",
    "title",
    "director",
    "cast",
    "country",
    "date_added",
    "release_year",
    "rating",
    "duration",
    "listed_in",
    "description",
    "year_added",
    "month_added",
    "month_name_added",
    "release_gap",
    "duration_value",
    "duration_unit",
}

COLOR_MAP = {"Movie": "#E50914", "TV Show": "#4B5563"}
MONTH_ORDER = [
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
]


@st.cache_data(show_spinner=False)
def load_data(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"Missing expected columns: {', '.join(sorted(missing))}")
    df["date_added"] = pd.to_datetime(df["date_added"], errors="coerce")
    for col in ["release_year", "year_added", "month_added", "release_gap", "duration_value"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    for col in ["type", "title", "director", "cast", "country", "rating", "duration", "listed_in", "description"]:
        df[col] = df[col].fillna("Unknown").astype(str)
    return df


@st.cache_data(show_spinner=False)
def explode_genres(df: pd.DataFrame) -> pd.DataFrame:
    g = df[["show_id", "type", "title", "release_year", "year_added", "listed_in"]].copy()
    g["genre"] = g["listed_in"].str.split(",")
    g = g.explode("genre")
    g["genre"] = g["genre"].str.strip()
    g = g[g["genre"] != ""]
    g["release_decade"] = (g["release_year"] // 10 * 10).astype("Int64")
    return g.drop(columns="listed_in")


@st.cache_data(show_spinner=False)
def explode_countries(df: pd.DataFrame) -> pd.DataFrame:
    c = df[["show_id", "type", "title", "release_year", "year_added", "country"]].copy()
    c["country"] = c["country"].str.split(",")
    c = c.explode("country")
    c["country"] = c["country"].str.strip()
    c = c[c["country"] != ""]
    c["release_decade"] = (c["release_year"] // 10 * 10).astype("Int64")
    return c


def show_missing_data_error(message: str) -> None:
    st.error(message)
    st.info(
        "To fix this, make sure `data/netflix_cleaned.csv` is present in the project folder "
        "with the cleaned columns produced by `01b_netflix_dataset_explorer.py`."
    )
    st.stop()


# Header
st.title("Netflix Dataset Explorer")
st.caption(
    "Explore the cleaned Netflix Movies and TV Shows catalog — content mix, trends over time, "
    "genres, countries, ratings, durations, and an interactive title finder."
)

if not DATA_PATH.exists():
    show_missing_data_error("Dataset file not found: `data/netflix_cleaned.csv`.")

try:
    df = load_data(DATA_PATH)
except Exception as exc:
    show_missing_data_error(f"Could not read `data/netflix_cleaned.csv`: {exc}")

if df.empty:
    show_missing_data_error("`data/netflix_cleaned.csv` is empty.")

genres_df = explode_genres(df)
countries_df = explode_countries(df)
known_countries_df = countries_df[countries_df["country"] != "Unknown"]

movies_df = df[df["type"] == "Movie"].copy()
tv_df = df[df["type"] == "TV Show"].copy()

# Tabs
tab_overview, tab_insights, tab_explore, tab_about = st.tabs(
    ["Overview", "Data insights", "Try it", "About the method"]
)

# ---------------------------------------------------------------------------
# TAB 1: OVERVIEW
# ---------------------------------------------------------------------------
with tab_overview:
    st.subheader("What this project is about")
    st.write(
        "This is an exploratory data analysis (EDA) project on the Netflix Movies and TV Shows catalog. "
        "It cleans the raw catalog records, splits multi-value fields like genres and countries, "
        "adds time and duration features, and visualizes how Netflix's library is shaped. "
        "There is no machine learning prediction model in this project — the focus is understanding the data clearly."
    )

    total_titles = len(df)
    n_movies = len(movies_df)
    n_tv = len(tv_df)
    movie_pct = n_movies / total_titles * 100
    tv_pct = n_tv / total_titles * 100
    min_year = int(df["release_year"].min())
    max_year = int(df["release_year"].max())
    n_countries = known_countries_df["country"].nunique()
    n_genres = genres_df["genre"].nunique()

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Total titles", f"{total_titles:,}")
    c2.metric("Movies", f"{n_movies:,}", f"{movie_pct:.1f}%")
    c3.metric("TV Shows", f"{n_tv:,}", f"{tv_pct:.1f}%")
    c4.metric("Countries*", f"{n_countries:,}")
    c5.metric("Genres", f"{n_genres:,}")
    st.caption(f"*Excludes 'Unknown'. Release years span {min_year}–{max_year}.")

    st.divider()
    st.subheader("Plain-language takeaways")

    top_year_series = df["year_added"].dropna().astype(int).value_counts()
    peak_year = int(top_year_series.index[0])
    peak_year_count = int(top_year_series.iloc[0])

    top_genre_series = genres_df.groupby("genre")["show_id"].nunique().sort_values(ascending=False)
    top_genre_name = top_genre_series.index[0]
    top_genre_count = int(top_genre_series.iloc[0])

    top_country_series = known_countries_df.groupby("country")["show_id"].nunique().sort_values(ascending=False)
    top_country_name = top_country_series.index[0]
    top_country_count = int(top_country_series.iloc[0])

    top_rating_series = df["rating"].value_counts()
    top_rating_name = top_rating_series.index[0]
    top_rating_count = int(top_rating_series.iloc[0])

    median_movie_min = movies_df["duration_value"].median()
    one_season_tv = int((tv_df["duration_value"] == 1).sum())
    one_season_pct = one_season_tv / n_tv * 100 if n_tv else 0

    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown(
            f"- **Mostly movies:** Movies make up **{movie_pct:.1f}%** ({n_movies:,}) of the catalog, "
            f"while TV shows make up **{tv_pct:.1f}%** ({n_tv:,}).\n"
            f"- **Peak additions year:** **{peak_year}** had the most titles added ({peak_year_count:,}).\n"
            f"- **Most common rating:** **{top_rating_name}** ({top_rating_count:,} titles)."
        )
    with col_b:
        st.markdown(
            f"- **Top genre:** **{top_genre_name}** appears on **{top_genre_count:,}** unique titles.\n"
            f"- **Top country:** **{top_country_name}** is listed on **{top_country_count:,}** titles.\n"
            f"- **Typical lengths:** The median movie is **{median_movie_min:.0f} minutes** long, "
            f"and **{one_season_pct:.1f}%** ({one_season_tv:,}) of TV shows have just 1 season."
        )

    st.divider()
    st.subheader("Saved charts from the notebook")
    p1 = OUTPUTS_DIR / "content_type_distribution.png"
    p2 = OUTPUTS_DIR / "titles_added_per_year.png"
    img_col1, img_col2 = st.columns(2)
    with img_col1:
        if p1.exists():
            st.image(str(p1), caption="Saved output: Movies vs TV Shows", width="stretch")
        else:
            st.info("Saved chart `outputs/content_type_distribution.png` not found. View the interactive version in **Data insights**.")
    with img_col2:
        if p2.exists():
            st.image(str(p2), caption="Saved output: Titles Added per Year by Type", width="stretch")
        else:
            st.info("Saved chart `outputs/titles_added_per_year.png` not found. View the interactive version in **Data insights**.")

# ---------------------------------------------------------------------------
# TAB 2: DATA INSIGHTS
# ---------------------------------------------------------------------------
with tab_insights:
    st.subheader("Interactive charts")
    st.caption("Hover over any chart to inspect exact counts. On mobile, scroll vertically through each section.")

    # Row 1: Content mix
    st.markdown("#### 1. Movies vs TV Shows")
    type_counts = df["type"].value_counts().reset_index()
    type_counts.columns = ["type", "count"]
    c1, c2 = st.columns(2)
    with c1:
        fig_type_bar = px.bar(
            type_counts,
            x="type",
            y="count",
            color="type",
            color_discrete_map=COLOR_MAP,
            text="count",
            title="Number of Titles by Type",
            labels={"type": "Content Type", "count": "Titles"},
        )
        fig_type_bar.update_layout(showlegend=False, height=340)
        st.plotly_chart(fig_type_bar, width="stretch")
    with c2:
        fig_type_pie = px.pie(
            type_counts,
            names="type",
            values="count",
            color="type",
            color_discrete_map=COLOR_MAP,
            hole=0.4,
            title="Share of Movies vs TV Shows",
        )
        fig_type_pie.update_traces(textinfo="percent+label")
        fig_type_pie.update_layout(showlegend=False, height=340)
        st.plotly_chart(fig_type_pie, width="stretch")

    # Row 2: Additions over time
    st.markdown("#### 2. Titles Added Over Time")
    add_chart_style = st.radio(
        "Chart style for yearly additions",
        ["Stacked bar", "Line trend"],
        horizontal=True,
        label_visibility="collapsed",
    )
    additions = (
        df.dropna(subset=["year_added"])
        .assign(year_added=lambda x: x["year_added"].astype(int))
        .groupby(["year_added", "type"])["show_id"]
        .count()
        .reset_index(name="count")
    )
    if add_chart_style == "Stacked bar":
        fig_add = px.bar(
            additions,
            x="year_added",
            y="count",
            color="type",
            color_discrete_map=COLOR_MAP,
            barmode="stack",
            title="Titles Added per Year by Type",
            labels={"year_added": "Year Added", "count": "Titles", "type": "Type"},
        )
    else:
        fig_add = px.line(
            additions,
            x="year_added",
            y="count",
            color="type",
            color_discrete_map=COLOR_MAP,
            markers=True,
            title="Titles Added per Year by Type",
            labels={"year_added": "Year Added", "count": "Titles", "type": "Type"},
        )
    fig_add.update_layout(height=360)
    st.plotly_chart(fig_add, width="stretch")

    month_counts = (
        df.dropna(subset=["month_name_added"])
        .groupby("month_name_added")["show_id"]
        .count()
        .reindex(MONTH_ORDER)
        .dropna()
        .reset_index(name="count")
    )
    fig_month = px.bar(
        month_counts,
        x="month_name_added",
        y="count",
        title="Titles Added by Month (All Years Combined)",
        labels={"month_name_added": "Month", "count": "Titles"},
        color_discrete_sequence=["#E50914"],
    )
    fig_month.update_layout(height=320)
    st.plotly_chart(fig_month, width="stretch")

    # Row 3: Release years
    st.markdown("#### 3. Release Year Distribution & Decade Mix")
    c1, c2 = st.columns(2)
    with c1:
        fig_rel = px.histogram(
            df,
            x="release_year",
            color="type",
            color_discrete_map=COLOR_MAP,
            nbins=30,
            title="Release Year Distribution",
            labels={"release_year": "Release Year", "count": "Titles", "type": "Type"},
        )
        fig_rel.update_layout(height=350)
        st.plotly_chart(fig_rel, width="stretch")
    with c2:
        decade_share = (
            pd.crosstab(df["release_year"] // 10 * 10, df["type"], normalize="index")
            .mul(100)
            .round(1)
            .reset_index()
            .melt(id_vars="release_year", var_name="type", value_name="share")
        )
        fig_decade = px.bar(
            decade_share,
            x="release_year",
            y="share",
            color="type",
            color_discrete_map=COLOR_MAP,
            barmode="stack",
            title="Share of Movies vs TV Shows by Release Decade (%)",
            labels={"release_year": "Release Decade", "share": "Share (%)", "type": "Type"},
        )
        fig_decade.update_layout(height=350)
        st.plotly_chart(fig_decade, width="stretch")

    # Row 4: Ratings
    st.markdown("#### 4. Content Ratings")
    c1, c2 = st.columns([1.4, 1])
    with c1:
        rating_type = df.groupby(["rating", "type"])["show_id"].count().reset_index(name="count")
        rating_order = df["rating"].value_counts().index.tolist()
        fig_rating = px.bar(
            rating_type,
            x="rating",
            y="count",
            color="type",
            color_discrete_map=COLOR_MAP,
            barmode="stack",
            category_orders={"rating": rating_order},
            title="Ratings by Content Type",
            labels={"rating": "Rating", "count": "Titles", "type": "Type"},
        )
        fig_rating.update_layout(height=380)
        st.plotly_chart(fig_rating, width="stretch")
    with c2:
        rating_share = (pd.crosstab(df["rating"], df["type"], normalize="columns") * 100).round(1)
        rating_share = rating_share.loc[rating_order]
        fig_rating_hm = go.Figure(
            data=go.Heatmap(
                z=rating_share.values,
                x=rating_share.columns.tolist(),
                y=rating_share.index.tolist(),
                text=rating_share.values,
                texttemplate="%{text:.1f}%",
                colorscale="Blues",
            )
        )
        fig_rating_hm.update_layout(
            title="Rating Share Within Each Type (%)",
            yaxis={"autorange": "reversed"},
            height=380,
        )
        st.plotly_chart(fig_rating_hm, width="stretch")

    # Row 5: Genres
    st.markdown("#### 5. Top 10 Genres")
    top_genres = (
        genres_df.groupby("genre")["show_id"]
        .nunique()
        .sort_values(ascending=False)
        .head(10)
    )
    top_genre_df = genres_df[genres_df["genre"].isin(top_genres.index)]
    c1, c2 = st.columns(2)
    with c1:
        fig_genres = px.bar(
            top_genres.sort_values().reset_index(name="titles"),
            x="titles",
            y="genre",
            orientation="h",
            title="Top 10 Genres by Number of Titles",
            labels={"titles": "Unique Titles", "genre": "Genre"},
            color_discrete_sequence=["#E50914"],
        )
        fig_genres.update_layout(height=380)
        st.plotly_chart(fig_genres, width="stretch")
    with c2:
        genre_type = pd.pivot_table(
            top_genre_df,
            index="genre",
            columns="type",
            values="show_id",
            aggfunc="nunique",
            fill_value=0,
        ).loc[top_genres.index]
        fig_genre_hm = go.Figure(
            data=go.Heatmap(
                z=genre_type.values,
                x=genre_type.columns.tolist(),
                y=genre_type.index.tolist(),
                text=genre_type.values,
                texttemplate="%{text}",
                colorscale="YlOrRd",
            )
        )
        fig_genre_hm.update_layout(
            title="Top 10 Genres by Content Type",
            yaxis={"autorange": "reversed"},
            height=380,
        )
        st.plotly_chart(fig_genre_hm, width="stretch")

    genre_decade = pd.crosstab(top_genre_df["genre"], top_genre_df["release_decade"]).loc[top_genres.index]
    fig_genre_dec = go.Figure(
        data=go.Heatmap(
            z=genre_decade.values,
            x=[str(int(c)) for c in genre_decade.columns],
            y=genre_decade.index.tolist(),
            text=genre_decade.values,
            texttemplate="%{text}",
            colorscale="YlOrRd",
        )
    )
    fig_genre_dec.update_layout(
        title="Top 10 Genres by Release Decade",
        yaxis={"autorange": "reversed"},
        height=390,
    )
    st.plotly_chart(fig_genre_dec, width="stretch")

    # Row 6: Countries
    st.markdown("#### 6. Top 10 Countries (Excluding 'Unknown')")
    top_countries = (
        known_countries_df.groupby("country")["show_id"]
        .nunique()
        .sort_values(ascending=False)
        .head(10)
    )
    top_country_df = known_countries_df[known_countries_df["country"].isin(top_countries.index)]
    c1, c2 = st.columns(2)
    with c1:
        fig_countries = px.bar(
            top_countries.sort_values().reset_index(name="titles"),
            x="titles",
            y="country",
            orientation="h",
            title="Top 10 Countries by Number of Titles",
            labels={"titles": "Unique Titles", "country": "Country"},
            color_discrete_sequence=["#E50914"],
        )
        fig_countries.update_layout(height=380)
        st.plotly_chart(fig_countries, width="stretch")
    with c2:
        country_type = (
            top_country_df.groupby(["country", "type"])["show_id"]
            .nunique()
            .reset_index(name="count")
        )
        fig_country_type = px.bar(
            country_type,
            x="country",
            y="count",
            color="type",
            color_discrete_map=COLOR_MAP,
            barmode="stack",
            category_orders={"country": top_countries.index.tolist()},
            title="Top Countries: Movies vs TV Shows",
            labels={"country": "Country", "count": "Unique Titles", "type": "Type"},
        )
        fig_country_type.update_layout(height=380)
        st.plotly_chart(fig_country_type, width="stretch")

    # Row 7: Duration & Seasons
    st.markdown("#### 7. Movie Durations & TV Show Seasons")
    movies_valid = movies_df.dropna(subset=["duration_value"]).copy()
    c1, c2 = st.columns(2)
    with c1:
        fig_dur = px.histogram(
            movies_valid,
            x="duration_value",
            nbins=30,
            title="Movie Duration Distribution (Minutes)",
            labels={"duration_value": "Duration (minutes)", "count": "Movies"},
            color_discrete_sequence=["#E50914"],
        )
        fig_dur.update_layout(height=350)
        st.plotly_chart(fig_dur, width="stretch")
    with c2:
        seasons_counts = (
            tv_df["duration_value"]
            .dropna()
            .astype(int)
            .value_counts()
            .sort_index()
            .reset_index()
        )
        seasons_counts.columns = ["seasons", "count"]
        fig_seasons = px.bar(
            seasons_counts,
            x="seasons",
            y="count",
            title="TV Shows by Number of Seasons",
            labels={"seasons": "Seasons", "count": "TV Shows"},
            color_discrete_sequence=["#4B5563"],
        )
        fig_seasons.update_xaxes(dtick=1)
        fig_seasons.update_layout(height=350)
        st.plotly_chart(fig_seasons, width="stretch")

    med_dur_decade = (
        movies_valid.assign(decade=lambda x: (x["release_year"] // 10 * 10).astype(int))
        .groupby("decade")["duration_value"]
        .median()
        .reset_index()
    )
    fig_med_dur = px.line(
        med_dur_decade,
        x="decade",
        y="duration_value",
        markers=True,
        title="Median Movie Duration by Release Decade",
        labels={"decade": "Release Decade", "duration_value": "Median Minutes"},
        color_discrete_sequence=["#E50914"],
    )
    fig_med_dur.update_layout(height=320)
    st.plotly_chart(fig_med_dur, width="stretch")

    # Row 8: Release gap
    st.markdown("#### 8. Release Gap (`year_added - release_year`)")
    gap_summary = (
        df.groupby("type")["release_gap"]
        .agg(Mean="mean", Median="median", Max="max")
        .round(1)
    )
    neg_gap_count = int((df["release_gap"] < 0).sum())
    c1, c2 = st.columns([1.2, 1])
    with c1:
        st.dataframe(gap_summary, width="stretch")
        st.caption(
            f"Note: {neg_gap_count} titles have a negative release gap (`year_added < release_year`). "
            "These were kept as-is from the source dataset."
        )
    with c2:
        st.write(
            "In plain words: **movies** tend to be added later after release than **TV shows**. "
            "The median TV show is added in the same year it was released (`0` years gap), "
            "while the median movie is added **2 years** after release."
        )

# ---------------------------------------------------------------------------
# TAB 3: TRY IT (INTERACTIVE CATALOG EXPLORER)
# ---------------------------------------------------------------------------
with tab_explore:
    st.subheader("Interactive Catalog Explorer")
    st.write(
        "Since this project has no predictive ML model, you can explore the cleaned dataset directly here. "
        "Filter by type, genre, country, rating, release year, or search by title, director, or cast."
    )

    all_genres = sorted(genres_df["genre"].unique().tolist())
    all_countries = sorted(known_countries_df["country"].unique().tolist())
    all_ratings = sorted(df["rating"].unique().tolist())
    year_min = int(df["release_year"].min())
    year_max = int(df["release_year"].max())

    f1, f2, f3 = st.columns([1.4, 1, 1])
    with f1:
        search_query = st.text_input(
            "Search title, director, or cast",
            placeholder="e.g. Stranger Things, Nolan, Shah Rukh Khan",
        )
    with f2:
        type_filter = st.selectbox("Content type", ["All", "Movie", "TV Show"])
    with f3:
        sort_option = st.selectbox(
            "Sort by",
            [
                "Most recently added",
                "Newest release year",
                "Oldest release year",
                "Title (A–Z)",
                "Longest duration / seasons",
            ],
        )

    f4, f5, f6 = st.columns(3)
    with f4:
        selected_genres = st.multiselect("Genres (matches any selected)", all_genres)
    with f5:
        selected_countries = st.multiselect("Countries (matches any selected)", all_countries)
    with f6:
        selected_ratings = st.multiselect("Ratings", all_ratings)

    year_range = st.slider(
        "Release year range",
        min_value=year_min,
        max_value=year_max,
        value=(year_min, year_max),
    )

    filtered = df.copy()
    filtered = filtered[
        (filtered["release_year"] >= year_range[0]) & (filtered["release_year"] <= year_range[1])
    ]

    if type_filter != "All":
        filtered = filtered[filtered["type"] == type_filter]

    if selected_ratings:
        filtered = filtered[filtered["rating"].isin(selected_ratings)]

    if selected_genres:
        genre_ids = genres_df[genres_df["genre"].isin(selected_genres)]["show_id"].unique()
        filtered = filtered[filtered["show_id"].isin(genre_ids)]

    if selected_countries:
        country_ids = known_countries_df[known_countries_df["country"].isin(selected_countries)]["show_id"].unique()
        filtered = filtered[filtered["show_id"].isin(country_ids)]

    if search_query.strip():
        q = search_query.strip()
        mask = (
            filtered["title"].str.contains(q, case=False, na=False, regex=False)
            | filtered["director"].str.contains(q, case=False, na=False, regex=False)
            | filtered["cast"].str.contains(q, case=False, na=False, regex=False)
        )
        filtered = filtered[mask]

    if sort_option == "Most recently added":
        filtered = filtered.sort_values(by=["date_added", "title"], ascending=[False, True], na_position="last")
    elif sort_option == "Newest release year":
        filtered = filtered.sort_values(by=["release_year", "title"], ascending=[False, True])
    elif sort_option == "Oldest release year":
        filtered = filtered.sort_values(by=["release_year", "title"], ascending=[True, True])
    elif sort_option == "Title (A–Z)":
        filtered = filtered.sort_values(by="title", ascending=True)
    elif sort_option == "Longest duration / seasons":
        filtered = filtered.sort_values(by=["duration_value", "title"], ascending=[False, True], na_position="last")

    st.divider()
    if filtered.empty:
        st.warning(
            "No titles matched your current filters. Try clearing the search box, "
            "widening the release year range, or removing a genre/country filter."
        )
    else:
        m1, m2, m3 = st.columns(3)
        m1.metric("Matching titles", f"{len(filtered):,}")
        m2.metric("Movies in selection", f"{int((filtered['type'] == 'Movie').sum()):,}")
        m3.metric("TV Shows in selection", f"{int((filtered['type'] == 'TV Show').sum()):,}")

        display_cols = [
            "title",
            "type",
            "release_year",
            "rating",
            "duration",
            "listed_in",
            "country",
            "date_added",
        ]
        table_df = filtered[display_cols].copy()
        table_df["date_added"] = table_df["date_added"].dt.strftime("%Y-%m-%d").fillna("Unknown")
        table_df = table_df.rename(
            columns={
                "title": "Title",
                "type": "Type",
                "release_year": "Release Year",
                "rating": "Rating",
                "duration": "Duration",
                "listed_in": "Genres",
                "country": "Country",
                "date_added": "Date Added",
            }
        )

        st.dataframe(table_df, width="stretch", hide_index=True, height=380)

        csv_bytes = filtered.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="Download matching rows as CSV",
            data=csv_bytes,
            file_name="netflix_filtered.csv",
            mime="text/csv",
        )

        with st.expander("Inspect a single title in detail"):
            options = (
                filtered["title"] + " (" + filtered["type"] + ", " + filtered["release_year"].astype(int).astype(str) + ")"
            ).tolist()
            # Keep selector snappy on large selections
            max_items = 200
            if len(options) > max_items:
                st.caption(f"Showing the first {max_items} titles in the picker. Narrow filters to find a specific title.")
                options = options[:max_items]
            chosen_idx = st.selectbox(
                "Pick a title",
                range(len(options)),
                format_func=lambda i: options[i],
            )
            row = filtered.iloc[chosen_idx]
            st.markdown(f"### {row['title']}")
            date_str = row["date_added"].strftime("%Y-%m-%d") if pd.notna(row["date_added"]) else "Unknown"
            st.write(
                f"**{row['type']}** · Released **{int(row['release_year'])}** · "
                f"Rating: **{row['rating']}** · Duration: **{row['duration']}** · "
                f"Added: **{date_str}**"
            )
            st.write(f"**Genres:** {row['listed_in']}")
            st.write(f"**Country:** {row['country']}")
            st.write(f"**Director:** {row['director']}")
            st.write(f"**Cast:** {row['cast']}")
            st.write(f"**Description:** {row['description']}")

# ---------------------------------------------------------------------------
# TAB 4: ABOUT THE METHOD
# ---------------------------------------------------------------------------
with tab_about:
    st.subheader("How the dataset was cleaned and analyzed")
    st.write(
        "All data cleaning and feature engineering live in `01b_netflix_dataset_explorer.py` "
        "(exported from Google Colab). This app reads the cleaned output `data/netflix_cleaned.csv` "
        "without altering its values or logic."
    )

    st.markdown("#### Cleaning steps")
    st.markdown(
        """
        1. **Fixed misplaced durations:** Rows where `rating` contained `"min"` had that value moved to `duration`, and `rating` was set to missing before imputation.
        2. **Trimmed extra spaces:** Stripped leading/trailing whitespace from `type`, `title`, `director`, `cast`, `country`, `date_added`, `rating`, `duration`, and `listed_in`.
        3. **Filled missing labels:** Missing `director`, `cast`, `country`, and `rating` values were filled with `"Unknown"`.
        4. **Removed duplicates:** Dropped duplicate rows while ignoring `show_id`, keeping the first occurrence (`8,806` unique titles remain).
        5. **Parsed dates & engineered time features:** Converted `date_added` to datetime and extracted `year_added`, `month_added`, `month_name_added`, and `release_gap = year_added - release_year`.
        6. **Parsed durations:** Extracted numeric `duration_value` and text `duration_unit`, normalizing `"Seasons"` to `"Season"`.
        7. **Split multi-value columns for charts:** Exploded comma-separated `listed_in` (genres) and `country` values so each title can be counted accurately per genre or country.
        """
    )

    st.markdown("#### Known limitations & data quirks")
    null_date_count = int(df["date_added"].isna().sum())
    neg_gap_count = int((df["release_gap"] < 0).sum())
    unknown_country_count = int((df["country"] == "Unknown").sum())
    unknown_director_count = int((df["director"] == "Unknown").sum())
    unknown_cast_count = int((df["cast"] == "Unknown").sum())
    min_added = df["date_added"].min().strftime("%Y-%m-%d") if df["date_added"].notna().any() else "Unknown"
    max_added = df["date_added"].max().strftime("%Y-%m-%d") if df["date_added"].notna().any() else "Unknown"

    st.markdown(
        f"""
        - **Snapshot cutoff:** `date_added` only covers **{min_added}** to **{max_added}**. Titles added after September 2021 are not in this dataset.
        - **Missing dates:** **{null_date_count}** rows have missing `date_added` (so `year_added`, `month_added`, `month_name_added`, and `release_gap` are also missing for those rows).
        - **Negative release gaps:** **{neg_gap_count}** rows have `release_gap < 0` (`year_added` earlier than `release_year`). These come from the original data and were not removed.
        - **Missing metadata:** **{unknown_director_count:,}** titles have `director = "Unknown"`, **{unknown_cast_count:,}** have `cast = "Unknown"`, and **{unknown_country_count:,}** have `country = "Unknown"`.
        - **No ML model or ratings/viewership data:** This dataset only contains catalog metadata, not user ratings, watch counts, or popularity scores.
        """
    )

    st.markdown("#### Dataset columns (`data/netflix_cleaned.csv`)")
    schema_rows = [
        ("show_id", "Unique identifier for each title"),
        ("type", "Movie or TV Show"),
        ("title", "Title name"),
        ("director", "Director(s), or 'Unknown' if missing"),
        ("cast", "Cast list, or 'Unknown' if missing"),
        ("country", "Country or comma-separated countries, or 'Unknown'"),
        ("date_added", "Date the title was added to Netflix"),
        ("release_year", "Original release year"),
        ("rating", "Content maturity rating (e.g., TV-MA, PG-13), or 'Unknown'"),
        ("duration", "Original duration string (minutes for movies, seasons for TV shows)"),
        ("listed_in", "Comma-separated genres/categories"),
        ("description", "Short synopsis"),
        ("year_added", "Year extracted from date_added"),
        ("month_added", "Month number (1–12) extracted from date_added"),
        ("month_name_added", "Month name extracted from date_added"),
        ("release_gap", "year_added minus release_year"),
        ("duration_value", "Numeric duration (minutes or number of seasons)"),
        ("duration_unit", "Unit ('min' or 'Season')"),
    ]
    st.dataframe(
        pd.DataFrame(schema_rows, columns=["Column", "Meaning"]),
        width="stretch",
        hide_index=True,
    )

    st.markdown(
        "Dataset source: [Netflix Movies and TV Shows on Kaggle](https://www.kaggle.com/datasets/shivamb/netflix-shows)"
    )
