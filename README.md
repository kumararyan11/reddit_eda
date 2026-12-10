# Exploratory Data Analysis of Reddit Posts using Python and SQL!!

EDA on 12,000 Reddit posts with **Pandas + SQL (SQLite)** to find why posts get deleted,
detect low-quality contributors, and study how post variables correlate.

## Run
    pip install pandas numpy matplotlib seaborn
    python generate_data.py     # builds data/reddit_posts.csv (skip if using real data)
    python analysis.py          # runs SQL + pandas analysis, saves charts to outputs/

## Structure
- `generate_data.py`  synthetic dataset generator (12,000 posts, 2,800 authors, 8 subreddits)
- `sql/queries.sql`   SELECT / INSERT / aggregate queries (window functions, CASE, JOIN)
- `analysis.py`       cleaning, SQL execution, contributor segmentation, correlations, charts
- `outputs/`          charts + CSVs (segments, flagged contributors, correlation matrix)

## Method
1. **Clean**: dedupe on `post_id`, fill missing flairs, derive hour/day/month.
2. **SQL**: load into SQLite; aggregate removals by type, subreddit, post type, hour.
3. **Segment contributors**: build `author_stats` (posts, avg score, upvote ratio, mod-removal rate);
   `INSERT` authors with >=3 posts and (mod-removal rate >= 30% OR upvote ratio < 0.6 and avg score < 5)
   into `flagged_contributors`; label High-impact / Regular / Occasional / Low-quality.
4. **Correlations**: Pearson matrix of engagement and content variables vs. moderator removal.

## Results (on the included dataset)
- 1,104 of 12,000 posts (9.2%) deleted; **68% were moderator removals**, 22.8% author-deleted, 9.1% spam-filter.
- 133 low-quality contributors (10.7% of eligible authors) account for **~66% of moderator removals**.
- Upvote ratio has the strongest (negative) correlation with moderator removal (r = -0.49);
  title length, post hour and body length show ~0 correlation.

## Data note
The bundled dataset is **synthetic** (Reddit's API/Pushshift access isn't available offline) and is
calibrated so the deleted-post split matches the 68% figure. To run on real data, put a CSV with the same
columns in `data/reddit_posts.csv` (e.g. from Kaggle Reddit datasets or PRAW) and re-run `analysis.py`.
Columns: post_id, author, subreddit, created_utc, flair, post_type, title_length, selftext_length,
has_link, over_18, hour, score, upvote_ratio, num_comments, num_awards, is_deleted, removal_type.
