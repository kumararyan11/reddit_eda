-- =====================================================================
-- Reddit EDA: SQL layer (SQLite). Demonstrates SELECT, INSERT, AGGREGATE
-- =====================================================================

-- Q1 [SELECT + AGGREGATE]: breakdown of deleted posts by removal type
SELECT removal_type,
       COUNT(*) AS n_posts,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct_of_deleted
FROM posts
WHERE is_deleted = 1
GROUP BY removal_type
ORDER BY n_posts DESC;

-- Q2 [AGGREGATE]: removal rate and engagement by subreddit
SELECT subreddit,
       COUNT(*) AS posts,
       ROUND(100.0 * SUM(is_deleted) / COUNT(*), 2) AS deleted_pct,
       ROUND(100.0 * SUM(removal_type = 'moderator') / COUNT(*), 2) AS mod_removed_pct,
       ROUND(AVG(score), 1) AS avg_score,
       ROUND(AVG(num_comments), 1) AS avg_comments
FROM posts
GROUP BY subreddit
ORDER BY mod_removed_pct DESC;

-- Q3 [AGGREGATE]: moderator-removal rate by post type
SELECT post_type,
       COUNT(*) AS posts,
       ROUND(100.0 * SUM(removal_type = 'moderator') / COUNT(*), 2) AS mod_removed_pct,
       ROUND(AVG(upvote_ratio), 3) AS avg_upvote_ratio
FROM posts
GROUP BY post_type
ORDER BY mod_removed_pct DESC;

-- Q4 [AGGREGATE]: per-contributor profile table
DROP TABLE IF EXISTS author_stats;
CREATE TABLE author_stats AS
SELECT author,
       COUNT(*)                                   AS posts,
       ROUND(AVG(score), 2)                       AS avg_score,
       ROUND(AVG(upvote_ratio), 3)                AS avg_upvote_ratio,
       ROUND(AVG(num_comments), 2)                AS avg_comments,
       SUM(removal_type = 'moderator')            AS mod_removals,
       ROUND(1.0 * SUM(removal_type = 'moderator') / COUNT(*), 3) AS mod_removal_rate
FROM posts
GROUP BY author;

-- Q5 [INSERT]: log low-quality contributors into their own table
DROP TABLE IF EXISTS flagged_contributors;
CREATE TABLE flagged_contributors (
    author TEXT PRIMARY KEY, posts INT, avg_score REAL,
    avg_upvote_ratio REAL, mod_removal_rate REAL, reason TEXT);

INSERT INTO flagged_contributors
SELECT author, posts, avg_score, avg_upvote_ratio, mod_removal_rate,
       CASE WHEN mod_removal_rate >= 0.30 THEN 'high mod-removal rate'
            ELSE 'low score + low upvote ratio' END
FROM author_stats
WHERE posts >= 3
  AND (mod_removal_rate >= 0.30 OR (avg_upvote_ratio < 0.60 AND avg_score < 5));

-- Q6 [SELECT]: share of all moderator removals caused by flagged contributors
SELECT COUNT(*) AS flagged_authors,
       (SELECT COUNT(*) FROM author_stats WHERE posts >= 3) AS eligible_authors,
       (SELECT SUM(mod_removals) FROM author_stats a JOIN flagged_contributors f USING(author)) AS mod_removals_by_flagged,
       (SELECT SUM(mod_removals) FROM author_stats) AS total_mod_removals
FROM flagged_contributors;

-- Q7 [AGGREGATE]: moderator removals by hour of day (top 5)
SELECT hour, COUNT(*) AS posts,
       ROUND(100.0 * SUM(removal_type = 'moderator') / COUNT(*), 2) AS mod_removed_pct
FROM posts GROUP BY hour ORDER BY mod_removed_pct DESC LIMIT 5;
