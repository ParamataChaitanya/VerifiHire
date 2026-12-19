"""Run with python prepare.py --demo or python prepare.py authorized.csv."""
import argparse
import html
import re
from pathlib import Path

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import StratifiedGroupKFold

FIELDS = ["title", "description", "requirements", "company_profile", "benefits"]


def clean(value):
    plain = re.sub(r"<[^>]+>", " ", html.unescape(value))
    return " ".join(plain.lower().split())


def demo():
    # Fictional fixtures exercise the loader and split logic only.
    roles = ["Museum guide", "Garden assistant", "Library aide", "Music tutor",
             "Lab intern", "Office clerk", "Data analyst", "Graphic designer",
             "Video editor", "Store associate", "Kitchen helper", "Park ranger",
             "Copy editor", "Web developer", "Field surveyor", "Sales trainee",
             "Math tutor", "Game tester", "Studio photographer", "Event planner"]
    rows = [(role, f"<p>Apply for the {role} placement with a portfolio.</p>", 0)
            for role in roles]
    rows += [(role, f"Send a deposit for the {role} position today.", 1)
             for role in roles[:10]]
    return pd.DataFrame(rows + [rows[0], ("", "", 0)], columns=["title","description","fraudulent"])


def groups(text):
    # Unsupervised duplicate screening only. Never reuse these features for training.
    matrix = TfidfVectorizer(max_df=0.03 if len(text)>1000 else 1.0, ngram_range=(1, 2), token_pattern=r"(?u)\b\w+\b").fit_transform(text)
    transpose = matrix.T.tocsr()
    parent = list(range(len(text)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    # Limit peak memory by comparing small blocks. Keep connected matches together.
    for start in range(0, len(text), 128):
        matches = (matrix[start:start+128] @ transpose).tocoo()
        for i, j in zip(matches.row[matches.data >= .90], matches.col[matches.data >= .90]):
            if start + i > j:
                parent[root(start + i)] = root(j)
    return [root(i) for i in range(len(text))]


def prepare(raw, out):
    if not {"description", "fraudulent"} <= set(raw):
        raise ValueError("Expected description and fraudulent columns in a UTF-8 CSV.")
    raw = raw.fillna("").astype(str)
    missing = raw.apply(lambda col: col.str.strip().eq("").sum())
    y = raw.fraudulent.str.strip()
    if not y.isin(["0", "1"]).all():
        raise ValueError("Check missing or invalid labels. Use only 0 and 1.")
    text = raw.reindex(columns=FIELDS, fill_value="").agg(" ".join, axis=1).map(clean)
    df = pd.DataFrame({"text": text, "fraudulent": y.astype(int)})
    df = df[df.text.str.contains(r"\w")].copy()
    empty = len(raw) - len(df)
    conflict = df.groupby("text").fraudulent.transform("nunique").gt(1)
    df = df[~conflict].drop_duplicates("text").reset_index(drop=True)
    if df.fraudulent.value_counts().reindex([0,1], fill_value=0).min() < 5:
        raise ValueError("Need at least five distinct examples per class after cleaning.")
    df["group"] = groups(df.text)
    # Five folds give approximately 60/20/20. No oversampling.
    cv = StratifiedGroupKFold(5, shuffle=True, random_state=42)
    for k, (_, idx) in enumerate(cv.split(df, df.fraudulent, df.group)):
        df.loc[idx, "split"] = ["test","validation","train","train","train"][k]
    counts = pd.crosstab(df.split, df.fraudulent)
    if (counts == 0).any().any() or len(counts) != 3:
        raise ValueError("Too few independent groups. Review class balance and duplicate clusters.")
    assert df.groupby("group").split.nunique().max() == 1
    out.mkdir(parents=True, exist_ok=True)
    for name, part in df.groupby("split"):
        part.drop(columns="split").to_csv(out / f"{name}.csv", index=False)
    summary = f"""VerifiHire | {out.name}
Raw rows {len(raw)} | unusable {empty} | conflicting rows excluded {conflict.sum()}
Exact repeats removed {len(raw)-empty-conflict.sum()-len(df)}
Retained {len(df)} | independent groups {df.group.nunique()}
Fraud share {df.fraudulent.mean():.2%}

Class counts (0 legitimate, 1 fraud)
{counts}

Missing fields before cleaning
{missing.to_string()}

Training text lengths in characters
{df.loc[df.split == 'train','text'].str.len().describe().to_string()}
"""
    print(summary)
    (out / "eda.txt").write_text(summary, encoding="utf8")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(11, 5), layout="constrained")
    counts.rename(columns={0:"Legitimate",1:"Fraud"}).plot.bar(ax=axes[0], rot=0, color=["#176b73","#d88036"])
    axes[0].set_ylabel("Postings")
    missing.sort_values().plot.barh(ax=axes[1], color="#176b73")
    axes[1].set_xlabel("Blank cells in source")
    fig.suptitle("VerifiHire | " + out.name)
    fig.savefig(out / "eda.png", dpi=130)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("csv", nargs="?")
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()
    if bool(args.csv) == args.demo:
        parser.error("Choose --demo OR a permitted CSV path.")
    prepare(demo() if args.demo else pd.read_csv(args.csv, dtype=str, keep_default_na=False),
            Path("results") / ("FICTIONAL" if args.demo else "local"))

