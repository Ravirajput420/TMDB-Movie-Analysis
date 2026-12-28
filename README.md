# Reel Insights: TMDB Movie Analysis

An analysis of about 2,500 movies using MySQL, Python, Pandas, visualizations and Streamlit.

## Project files
- `01_data_cleaning.ipynb`: cleans the six CSV files and loads them into MySQL
- `02_sql_analysis.ipynb`: 10 SQL questions
- `03_pandas_analysis.ipynb`: 10 Pandas questions
- `04_visualizations.ipynb`: 11 charts with insights
- `app.py`: Streamlit app (Filters, Dashboard, Query Explorer)
- `data/`: CSV files and database export

## How to run
1. Create a MySQL database named `tmdb_analysis`.
2. Add your MySQL password in the notebooks and `app.py`.
3. Install: `pip install pandas numpy matplotlib seaborn plotly streamlit mysql-connector-python`
4. Run notebook 01 first.
5. Start the app: `python -m streamlit run app.py`

## Top 5 insights and recommendations

1. **Bigger budgets usually earn more** (correlation 0.68), but 273 films spent above average and earned below average.
   *Recommendation:* do not approve a film on budget size alone.

2. **Adventure earns the most on average** (about $401M), while Animation earns $382M on a smaller budget.
   *Recommendation:* consider Animation when looking for strong returns.

3. **Horror is cheap to make** (typical budget $14.2M, revenue $83.1M).
   *Recommendation:* Horror is a good option for smaller studios.

4. **Spending more does not improve ratings** (correlation -0.12). War, History and Music are rated highest.
   *Recommendation:* streaming platforms can use these genres for well-rated content.

5. **Familiar stories are common:** 449 movies are based on books and 416 are sequels.
   *Recommendation:* compare their earnings with original films before investing, as this project did not test that.

## Limitations
- Zero budget or revenue means unknown, so those movies are left out of money calculations.
- The data mostly contains well-known movies, so results may not apply to smaller films.