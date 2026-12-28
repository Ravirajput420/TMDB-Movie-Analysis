import pandas as pd
import mysql.connector
import streamlit as st
import plotly.express as px
st.set_page_config(page_title="Reel Insights", layout="wide")

# Read a SQL query from MySQL into a table
@st.cache_data
def run_query(query):
    connection = mysql.connector.connect(
        user="root", host="localhost",
        password="your_password", database="tmdb_analysis")
    cursor = connection.cursor()
    cursor.execute(query)
    df = pd.DataFrame(cursor.fetchall(), columns=cursor.column_names)
    connection.close()
    return df

movies = run_query("SELECT * FROM movies")
genre_links = run_query("""SELECT mg.movie_id, g.genre_name
    FROM movie_genres mg JOIN genres g ON mg.genre_id = g.genre_id""")
movies["year"] = pd.to_datetime(movies["release_date"]).dt.year

# Sidebar filters (visible on every page)
st.sidebar.title("Filters")
genre_choice = st.sidebar.multiselect(
    "Genre", sorted(genre_links["genre_name"].unique()), key="genre")
min_year, max_year = int(movies["year"].min()), int(movies["year"].max())
year_range = st.sidebar.slider(
    "Release year", min_year, max_year, (min_year, max_year), key="years")
min_rating = st.sidebar.slider("Minimum rating", 0.0, 10.0, 0.0, 0.5, key="rating")
language = st.sidebar.selectbox(
    "Language", ["All"] + sorted(movies["original_language"].unique()), key="language")

# Apply the filters
filtered = movies[movies["year"].between(*year_range) &
                  (movies["vote_average"] >= min_rating)]
if genre_choice:
    ids = genre_links[genre_links["genre_name"].isin(genre_choice)]["movie_id"]
    filtered = filtered[filtered["movie_id"].isin(ids)]
if language != "All":
    filtered = filtered[filtered["original_language"] == language]

st.sidebar.metric("Matching movies", len(filtered))

page = st.sidebar.radio("Page", ["Filters", "Dashboard", "Query Explorer"])
st.title("Reel Insights: TMDB Movie Analysis")

if page == "Filters":
    st.dataframe(filtered[["title", "year", "original_language", "vote_average"]])

elif page == "Dashboard":
    if filtered.empty:
        st.warning("No movies match these filters.")
        st.stop()

    cast = run_query("SELECT movie_id, person_id FROM `cast`")
    ids = filtered["movie_id"]
    selected_genres = genre_links[genre_links["movie_id"].isin(ids)]

    # KPI cards
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total movies", len(filtered))
    c2.metric("Genres", selected_genres["genre_name"].nunique())
    c3.metric("Actors", cast[cast["movie_id"].isin(ids)]["person_id"].nunique())
    c4.metric("Average rating", round(filtered["vote_average"].mean(), 2))

    # Top 10 movies by revenue
    top10 = filtered.nlargest(10, "revenue").copy()
    top10["movie"] = top10["title"] + " (" + top10["year"].astype(str) + ")"
    fig = px.bar(top10, x="revenue", y="movie", orientation="h",
                 title="Top 10 Movies by Revenue")
    fig.update_yaxes(autorange="reversed")
    st.plotly_chart(fig)

    # Genre distribution
    counts = selected_genres["genre_name"].value_counts().reset_index()
    st.plotly_chart(px.bar(counts, x="genre_name", y="count",
                           title="Genre Distribution"))

    # Budget vs revenue (zero means unknown)
    money = filtered[(filtered["budget"] > 0) & (filtered["revenue"] > 0)]
    st.plotly_chart(px.scatter(money, x="budget", y="revenue",
                               hover_name="title", title="Budget vs Revenue"))

    # Text insight
    totals = (selected_genres.merge(money[["movie_id", "revenue"]], on="movie_id")
              .groupby("genre_name")["revenue"].sum())
    if not totals.empty:
        st.info(f"Highest grossing genre in this selection is {totals.idxmax()}, "
                f"with ${totals.max() / 1e9:.1f} billion in total revenue.")
elif page == "Query Explorer":
    st.caption("These saved queries use the full dataset, not the sidebar filters.")
    join = """FROM movies m JOIN movie_genres mg ON m.movie_id = mg.movie_id
              JOIN genres g ON mg.genre_id = g.genre_id"""

    # name: (SQL, chart x, chart y, insight)
    queries = {
        "1. Action movies after 2015": (
            f"""SELECT m.title, m.release_date {join}
            WHERE g.genre_name = 'Action' AND m.release_date > '2015-12-31'
            ORDER BY m.release_date""",
            "year", "movies",
            "268 Action movies were released after 2015."),
        "2. Top 10 movies by revenue": (
            f"""SELECT m.title, m.revenue,
            GROUP_CONCAT(g.genre_name SEPARATOR ', ') AS genres {join}
            GROUP BY m.movie_id, m.title, m.revenue
            ORDER BY m.revenue DESC LIMIT 10""",
            "title", "revenue",
            "Avatar leads, and Adventure appears in 9 of the top 10."),
        "3. Budget and revenue by genre": (
            f"""SELECT g.genre_name, ROUND(AVG(m.budget)) AS avg_budget,
            ROUND(AVG(m.revenue)) AS avg_revenue {join}
            WHERE m.budget > 0 AND m.revenue > 0
            GROUP BY g.genre_name ORDER BY avg_revenue DESC""",
            "genre_name", ["avg_budget", "avg_revenue"],
            "Adventure has the highest average revenue, about $401 million."),
        "4. Top 10 actors": (
            """SELECT actor_name, COUNT(DISTINCT movie_id) AS movie_count
            FROM `cast` GROUP BY person_id, actor_name
            ORDER BY movie_count DESC LIMIT 10""",
            "actor_name", "movie_count",
            "Samuel L. Jackson appears the most, in 39 movies."),
        "5. Directors with more than 3 movies": (
            """SELECT person_name, COUNT(DISTINCT movie_id) AS movie_count
            FROM crew WHERE job = 'Director'
            GROUP BY person_id, person_name
            HAVING COUNT(DISTINCT movie_id) > 3 ORDER BY movie_count DESC""",
            "person_name", "movie_count",
            "217 directors qualify, led by Steven Spielberg with 27."),
        "6. Top 10 keywords": (
            """SELECT keyword_name, COUNT(DISTINCT movie_id) AS movie_count
            FROM movie_keywords GROUP BY keyword_id, keyword_name
            ORDER BY movie_count DESC LIMIT 10""",
            "keyword_name", "movie_count",
            "Adaptations (449 movies) and sequels (416) are the top keywords."),
        "7. High budget, low revenue": (
            """SELECT title, budget, revenue FROM movies
            WHERE budget > 0 AND revenue > 0
            AND budget > (SELECT AVG(budget) FROM movies WHERE budget > 0)
            AND revenue < (SELECT AVG(revenue) FROM movies WHERE revenue > 0)
            ORDER BY budget DESC""",
            "budget", "revenue",
            "273 movies had above-average budgets but below-average revenue."),
        "8. Actors in Christopher Nolan movies": (
            """SELECT c.actor_name, COUNT(DISTINCT c.movie_id) AS movie_count
            FROM `cast` c JOIN crew cr ON c.movie_id = cr.movie_id
            WHERE cr.job = 'Director' AND cr.person_name = 'Christopher Nolan'
            GROUP BY c.person_id, c.actor_name ORDER BY movie_count DESC""",
            "actor_name", "movie_count",
            "84 actors appear, and Michael Caine leads with 6 movies."),
        "9. Average rating by genre": (
            f"""SELECT g.genre_name, COUNT(*) AS movie_count,
            ROUND(AVG(m.vote_average), 2) AS avg_rating {join}
            GROUP BY g.genre_id, g.genre_name HAVING COUNT(*) >= 20
            ORDER BY avg_rating DESC""",
            "genre_name", "avg_rating",
            "War has the highest average rating, 7.36."),
        "10. Movies with the most keywords": (
            """SELECT m.title, COUNT(DISTINCT mk.keyword_id) AS keyword_count
            FROM movies m JOIN movie_keywords mk ON m.movie_id = mk.movie_id
            GROUP BY m.movie_id, m.title
            ORDER BY keyword_count DESC LIMIT 10""",
            "title", "keyword_count",
            "Smile 2 has the most keywords, 98."),
    }

    choice = st.selectbox("Choose a query", list(queries))
    sql, x, y, insight = queries[choice]
    df = run_query(sql)
    st.dataframe(df)

    chart = df.copy()
    if x == "year":
        years = pd.to_datetime(chart["release_date"]).dt.year
        chart = years.value_counts().sort_index().reset_index()
        chart.columns = ["year", "movies"]
    for col in (y if isinstance(y, list) else [y]):
        chart[col] = pd.to_numeric(chart[col])

    if x == "budget":
        fig = px.scatter(chart, x=x, y=y, hover_name="title")
    else:
        fig = px.bar(chart.head(20), x=x, y=y, barmode="group")
    st.plotly_chart(fig)
    st.info(insight)