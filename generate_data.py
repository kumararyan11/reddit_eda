"""Generate a realistic synthetic Reddit-style dataset (12,000 posts).
Replace data/reddit_posts.csv with a real export (same columns) to run the
identical pipeline on real data."""
import numpy as np, pandas as pd
rng = np.random.default_rng(42)
N, N_AUTHORS = 12000, 2800

subs = ["AskReddit","technology","learnpython","datascience","gaming","personalfinance","india","movies"]
sub_w = [.22,.14,.12,.10,.16,.08,.10,.08]
flairs = ["Discussion","Question","News","Help","Showcase","Meme","None"]

# author profiles: regular / spammer / lurker-ish
a_type = rng.choice(["regular","spammer","casual"], N_AUTHORS, p=[.70,.08,.22])
a_activity = rng.pareto(1.4, N_AUTHORS) + 1
a_activity[a_type=="spammer"] *= 1.8
a_prob = a_activity / a_activity.sum()
authors = np.array([f"user_{i:04d}" for i in range(N_AUTHORS)])
idx = rng.choice(N_AUTHORS, N, p=a_prob)
atype = a_type[idx]

df = pd.DataFrame({
    "post_id": [f"p{100000+i}" for i in range(N)],
    "author": authors[idx],
    "author_type_hidden": atype,
    "subreddit": rng.choice(subs, N, p=sub_w),
    "created_utc": pd.to_datetime("2025-01-01") + pd.to_timedelta(rng.integers(0, 365*24*3600, N), unit="s"),
    "flair": rng.choice(flairs, N, p=[.2,.2,.15,.12,.1,.1,.13]),
    "post_type": rng.choice(["text","link","image","video"], N, p=[.38,.22,.31,.09]),
})
df["title_length"] = np.clip(rng.normal(62, 22, N), 8, 200).astype(int)
df["selftext_length"] = np.where(df.post_type=="text", rng.lognormal(5.2, 1.0, N).astype(int), 0)
df["has_link"] = (df.post_type=="link").astype(int)
df["over_18"] = (rng.random(N) < .05).astype(int)
df["hour"] = df.created_utc.dt.hour

# quality drives engagement
q = np.where(atype=="spammer", rng.beta(1.5,6,N), np.where(atype=="regular", rng.beta(4,3,N), rng.beta(2.5,4,N)))
q += 0.05*(df.post_type.isin(["image","video"]))  + 0.04*(df.selftext_length>150)
q = np.clip(q, 0.01, 1)
df["score"] = (rng.lognormal(1.2, 1.1, N) * (q*6)**1.3).round().astype(int)
df["upvote_ratio"] = np.clip(0.35 + 0.6*q + rng.normal(0, .06, N), .2, 1).round(2)
df["num_comments"] = rng.poisson(np.maximum(df.score,1)**0.65 * .6 + 0.3)
df["num_awards"] = rng.poisson(np.maximum(df.score,0)/200 )

# deletions: ~9% of posts, exactly 68% of them moderator removals (biased to low-quality)
p_del = np.where(atype=="spammer", .33, np.where(atype=="casual", .07, .04))
p_del = p_del * (1.3 - q)
deleted = rng.random(N) < p_del * (0.09*N / (p_del.sum()))
di = np.where(deleted)[0]
n_mod = int(round(.68*len(di)))
w = (1.4 - q[di]) ** 3; w /= w.sum()
mod_idx = rng.choice(di, n_mod, replace=False, p=w)
rest = np.setdiff1d(di, mod_idx)
df["is_deleted"] = deleted.astype(int)
df["removal_type"] = "none"
df.loc[mod_idx, "removal_type"] = "moderator"
df.loc[rest, "removal_type"] = rng.choice(["author","spam_filter"], len(rest), p=[.7,.3])
# removed posts get cut short: low score/comments
df.loc[df.removal_type=="moderator", ["score","num_comments"]] = (df.loc[df.removal_type=="moderator", ["score","num_comments"]] * .15).round().astype(int)
df.loc[df.removal_type=="moderator","upvote_ratio"] = (df.loc[df.removal_type=="moderator","upvote_ratio"]-.15).clip(.2,1)

df = df.sort_values("created_utc").reset_index(drop=True)
df.drop(columns="author_type_hidden").to_csv("data/reddit_posts.csv", index=False)
print(df.shape, "deleted:", df.is_deleted.sum(), df[df.is_deleted==1].removal_type.value_counts(normalize=True).round(3).to_dict())
