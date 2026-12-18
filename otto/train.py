import matplotlib.pyplot as plt
import mlflow
import pandas as pd

PATH = "/data/otto_sample.parquet"
K = 20


class Otto(mlflow.pyfunc.PythonModel):
    def __init__(self, popular, history, n):
        self.popular = popular
        self.history = history if n else {}
        self.n = n

    def recommend(self, session):
        recent = self.history.get(session, [])[: self.n]
        return list(dict.fromkeys(recent + self.popular))[:K]

    def predict(self, context, model_input):
        return [self.recommend(s) for s in model_input["session"]]


def evaluate(model, targets):
    rows = []
    for session, actual in targets.items():
        items = model.recommend(session)
        hits = len(actual.intersection(items))
        rows.append((session, hits / len(actual), hits / K, int(hits > 0)))
    scores = pd.DataFrame(rows, columns=["session", "recall_20", "precision_20", "hit_rate_20"])
    return scores.set_index("session")


def eda(data, days):
    counts = pd.crosstab(days, data.type)
    counts.plot.bar(subplots=True, figsize=(8, 8), rot=0)
    plt.tight_layout()
    mlflow.log_figure(plt.gcf(), "eda/events.png")
    plt.close()
    mlflow.log_text(counts.to_csv(), "eda/events.csv")
    mlflow.log_dict(
        {
            "rows": len(data),
            "sessions": data.session.nunique(),
            "items": data.aid.nunique(),
            "missing": data.isna().sum().to_dict(),
            "click_share": float((data.type == "clicks").mean()),
        },
        "eda/summary.json",
    )


def main():
    data = pd.read_parquet(PATH)
    days = pd.to_datetime(data.ts, unit="ms", utc=True).dt.date
    train = data[days < days.max()]
    val = data[days == days.max()]
    popular = train.aid.value_counts().head(K).index.tolist()
    recent = train.sort_values("ts", ascending=False, kind="stable").drop_duplicates(
        ["session", "aid"]
    )
    history = recent.groupby("session").aid.agg(list).to_dict()
    targets = val.groupby("session").aid.agg(set).to_dict()

    mlflow.set_experiment("OTTO")
    inputs = {
        name: mlflow.data.from_pandas(frame, source=PATH, name=f"otto_{name}")
        for name, frame in [("train", train), ("validation", val)]
    }
    results = []
    for n in [0, 1, 10]:
        with mlflow.start_run(run_name=f"recent_{n}") as run:
            for name, dataset in inputs.items():
                mlflow.log_input(dataset, context=name)
            mlflow.log_params({"recent": n, "k": K, "val_day_utc": str(days.max())})
            if n == 0:
                eda(data, days)
            model = Otto(popular, history, n)
            scores = evaluate(model, targets)
            metrics = scores.mean().to_dict()
            mlflow.log_metrics(metrics)
            mlflow.log_text(scores.head(100).to_csv(), "scores_sample.csv")
            mlflow.pyfunc.log_model(
                "model", python_model=model, pip_requirements=["mlflow==2.19.0", "pandas"]
            )
            version = mlflow.register_model(f"runs:/{run.info.run_id}/model", "otto")
            results.append({"recent": n, "version": version.version, **metrics})
            print(results[-1])

    best = max(results, key=lambda row: row["recall_20"])
    mlflow.MlflowClient().set_registered_model_alias("otto", "champion", best["version"])


if __name__ == "__main__":
    main()
