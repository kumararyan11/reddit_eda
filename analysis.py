"""Exploratory Data Analysis on Reddit posts using Pandas + SQL (SQLite)."""
import sqlite3, pandas as pd, numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, seaborn as sns
sns.set_theme(style="whitegrid", context="notebook")

# ---------- 1. LOAD + CLEAN ----------
df = pd.read_csv("data/reddit_posts.csv", parse_dates=["created_utc"])
print("Shape:", df.shape)
print("Missing values:\n", df.isna().sum()[df.isna().sum() > 0], "\n")
df = df.drop_duplicates("post_id")
df["flair"] = df["flair"].fillna("None")
df["dow"] = df.created_utc.dt.day_name()
df["month"] = df.created_utc.dt.to_period("M").astype(str)
print(df[["score","upvote_ratio","num_comments","title_length"]].describe().round(2), "\n")

# ---------- 2. LOAD INTO SQL ----------
con = sqlite3.connect("data/reddit.db")
df.to_sql("posts", con, if_exists="replace", index=False)
sql = open("sql/queries.sql").read()
blocks = [b.strip() for b in sql.split(";") if b.strip()]
results = {}
for b in blocks:
    label = next((l for l in b.splitlines() if l.startswith("-- Q")), "")
    cur = con.execute(b)
    if cur.description:
        out = pd.DataFrame(cur.fetchall(), columns=[d[0] for d in cur.description])
        results[label[3:5]] = out
        print(label.strip("- "), "\n", out.to_string(index=False), "\n")
con.commit()

deleted = df[df.is_deleted == 1]
mod_share = (deleted.removal_type == "moderator").mean() * 100
print(f"KEY INSIGHT: {mod_share:.1f}% of {len(deleted)} deleted posts were moderator removals\n")

# ---------- 3. CONTRIBUTOR SEGMENTATION ----------
a = pd.read_sql("SELECT * FROM author_stats", con)
flag = pd.read_sql("SELECT author, reason FROM flagged_contributors", con)
hi_score = a[a.posts >= 5].avg_score.quantile(.75)
def segment(r):
    if r.author in set(flag.author): return "Low-quality"
    if r.posts >= 5 and r.avg_score >= hi_score and r.mod_removals == 0: return "High-impact"
    if r.posts >= 3: return "Regular"
    return "Occasional"
a["segment"] = a.apply(segment, axis=1)
seg = a.groupby("segment").agg(authors=("author","count"), posts=("posts","sum"),
        avg_score=("avg_score","mean"), avg_ratio=("avg_upvote_ratio","mean"),
        mod_removal_rate=("mod_removal_rate","mean")).round(3)
seg["pct_of_posts"] = (100*seg.posts/seg.posts.sum()).round(1)
print("CONTRIBUTOR SEGMENTS\n", seg, "\n")
seg.to_csv("outputs/contributor_segments.csv")
flag.merge(a, on="author").sort_values("mod_removal_rate", ascending=False).to_csv("outputs/flagged_contributors.csv", index=False)

lq_mod = a[a.segment=="Low-quality"].mod_removals.sum(); tot_mod = a.mod_removals.sum()
print(f"Low-quality contributors = {(a.segment=='Low-quality').sum()/ (a.posts>=3).sum()*100:.1f}% of eligible authors "
      f"but {lq_mod/tot_mod*100:.1f}% of moderator removals\n")

# ---------- 4. CORRELATIONS ----------
num = ["score","upvote_ratio","num_comments","num_awards","title_length","selftext_length","hour"]
df["mod_removed"] = (df.removal_type == "moderator").astype(int)
corr = df[num + ["mod_removed"]].corr().round(2)
print("CORRELATION with mod_removed:\n", corr["mod_removed"].drop("mod_removed").sort_values(), "\n")
corr.to_csv("outputs/correlations.csv")

# ---------- 5. CHARTS ----------
fig, ax = plt.subplots(1, 2, figsize=(13, 4.5))
rt = deleted.removal_type.value_counts()
ax[0].pie(rt, labels=[f"{k}\n{v/rt.sum()*100:.0f}%" for k,v in rt.items()], startangle=90,
          colors=["#d1495b","#edae49","#00798c"], wedgeprops=dict(width=.45))
ax[0].set_title("Why were posts deleted?")
s2 = results["Q2"].sort_values("mod_removed_pct")
ax[1].barh(s2.subreddit, s2.mod_removed_pct, color="#d1495b"); ax[1].set_xlabel("% of posts removed by moderators")
ax[1].set_title("Moderator removal rate by subreddit")
plt.tight_layout(); plt.savefig("outputs/01_deletions.png", dpi=150); plt.close()

plt.figure(figsize=(8,6.5)); sns.heatmap(corr, annot=True, cmap="RdBu_r", center=0, fmt=".2f", square=True)
plt.title("Correlation matrix"); plt.tight_layout(); plt.savefig("outputs/02_correlations.png", dpi=150); plt.close()

fig, ax = plt.subplots(1, 2, figsize=(13, 4.5))
order = ["High-impact","Regular","Occasional","Low-quality"]
sns.barplot(data=a, x="segment", y="avg_score", order=order, ax=ax[0], palette="viridis", errorbar=None)
ax[0].set_title("Average score by contributor segment")
sns.barplot(data=a, x="segment", y="mod_removal_rate", order=order, ax=ax[1], palette="rocket", errorbar=None)
ax[1].set_title("Mean moderator-removal rate by segment")
plt.tight_layout(); plt.savefig("outputs/03_segments.png", dpi=150); plt.close()

fig, ax = plt.subplots(1, 2, figsize=(13, 4.5))
sns.boxplot(data=df, x="removal_type", y="upvote_ratio", ax=ax[0], palette="Set2")
ax[0].set_title("Upvote ratio by removal type")
hr = df.groupby("hour").mod_removed.mean()*100
ax[1].plot(hr.index, hr.values, marker="o", color="#d1495b"); ax[1].set_xlabel("Hour of day (UTC)")
ax[1].set_ylabel("% mod-removed"); ax[1].set_title("Moderator removals by hour")
plt.tight_layout(); plt.savefig("outputs/04_quality_signals.png", dpi=150); plt.close()
print("Charts saved to outputs/")
