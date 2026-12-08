"""Лабораторная 6. Логистическая регрессия на датасете Titanic."""

from argparse import ArgumentParser
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "titanic" / "train.csv"
TARGET = "Survived"
NUMERIC_FEATURES = ["Age", "Fare", "SibSp", "Parch"]
SEED = 42
TEST_SIZE = 0.2
LEARNING_RATES = (0.01, 0.1, 1.0)
ITERATIONS = (5, 30, 300)
METHODS = {"gd": "Градиентный спуск", "newton": "Метод Ньютона"}


def prepare_data(data):
    labels = data[TARGET].to_numpy()
    rng = np.random.default_rng(SEED)
    train_ids, test_ids = [], []
    for label in (0, 1):
        indices = rng.permutation(np.flatnonzero(labels == label))
        n_test = round(len(indices) * TEST_SIZE)
        test_ids.extend(indices[:n_test])
        train_ids.extend(indices[n_test:])
    train, test = data.iloc[train_ids], data.iloc[test_ids]

    medians = train[NUMERIC_FEATURES].median()
    train_numeric = train[NUMERIC_FEATURES].fillna(medians)
    means = train_numeric.mean()
    scales = train_numeric.std(ddof=0).replace(0, 1)
    port_mode = train["Embarked"].mode().iloc[0]

    def feature_matrix(rows):
        numeric = rows[NUMERIC_FEATURES].fillna(medians)
        standardized = ((numeric - means) / scales).to_numpy()
        port = rows["Embarked"].fillna(port_mode)
        # Опорные категории: первый класс, male и порт S.
        return np.column_stack((
            np.ones(len(rows)), standardized,
            rows["Pclass"] == 2, rows["Pclass"] == 3, rows["Sex"] == "female",
            port == "C", port == "Q",
        ))

    return feature_matrix(train), feature_matrix(test), labels[train_ids], labels[test_ids]


def sigmoid(logits):
    """Сигмоида в форме, устойчивой для больших по модулю логитов."""
    return np.exp(-np.logaddexp(0.0, -logits))


def log_loss(labels, logits):
    """Средняя бинарная кросс-энтропия, вычисленная через логиты."""
    return np.logaddexp(0.0, (1 - 2 * labels) * logits).mean()


def fit_logistic_regression(x, y, learning_rate, iterations, method):
    if method not in METHODS:
        raise ValueError(f"Неизвестный метод оптимизации: {method}")

    weights = np.zeros(x.shape[1])
    for _ in range(iterations):
        probabilities = sigmoid(x @ weights)
        gradient = x.T @ (probabilities - y) / len(y)
        direction = gradient
        if method == "newton":
            variance = probabilities * (1 - probabilities)
            hessian = (x.T * variance) @ x / len(y)
            direction = np.linalg.solve(hessian, gradient)
        weights -= learning_rate * direction
    return weights


def classification_metrics(labels, probabilities):
    predicted = probabilities >= 0.5
    tn = int(np.count_nonzero((labels == 0) & ~predicted))
    fp = int(np.count_nonzero((labels == 0) & predicted))
    fn = int(np.count_nonzero((labels == 1) & ~predicted))
    tp = int(np.count_nonzero((labels == 1) & predicted))
    return {
        "accuracy": (tn + tp) / len(labels),
        "precision": tp / (tp + fp) if tp + fp else 0.0,
        "recall": tp / (tp + fn) if tp + fn else 0.0,
        "f1": 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else 0.0,
        "TN": tn, "FP": fp, "FN": fn, "TP": tp,
    }


def run_experiments(x_train, x_test, y_train, y_test):
    results = []
    for method, rate, iterations in product(METHODS, LEARNING_RATES, ITERATIONS):
        weights = fit_logistic_regression(x_train, y_train, rate, iterations, method)
        results.append({
            "method": method, "rate": rate, "iterations": iterations,
            "loss": log_loss(y_train, x_train @ weights),
            **classification_metrics(y_test, sigmoid(x_test @ weights)),
        })
    return pd.DataFrame(results)


def describe_data(data):
    stats = data.describe(percentiles=[0.25, 0.5, 0.75, 0.9]).T
    stats["missing"] = data.isna().sum()
    return stats


def save_plots(data, stats, results, directory):
    import matplotlib

    matplotlib.use("Agg")
    matplotlib.rcParams["svg.fonttype"] = "none"
    import matplotlib.pyplot as plt

    directory.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(3, 3, figsize=(11, 6), layout="constrained")
    for ax, (column, row) in zip(axes.flat, stats.iterrows()):
        ax.boxplot(data[column].dropna(), orientation="horizontal", whis=(0, 100),
                   showmeans=True, widths=0.48)
        ax.axvline(row["90%"], color="#1765bd", linestyle="--", linewidth=1)
        ax.set_title(f'{column}\nn = {row["count"]:.0f}   s = {row["std"]:.2f}', fontsize=10)
        ax.set_yticks([])
        ax.grid(axis="x", alpha=0.25)
    for ax, column in zip(axes.flat[len(stats):], ("Sex", "Embarked")):
        counts = data[column].fillna("Пропуск").value_counts()
        bars = ax.bar(counts.index, counts, color="#4c78a8")
        ax.bar_label(bars, padding=2, fontsize=9)
        ax.set_ylim(0, counts.max() * 1.18)
        ax.set_title(column, fontsize=10)
        ax.set_ylabel("Число пассажиров", fontsize=9)
    fig.savefig(directory / "statistics.svg")
    plt.close(fig)

    fig, axes = plt.subplots(2, 2, figsize=(9, 6), sharex=True, sharey="row", layout="constrained")
    for col, (method, name) in enumerate(METHODS.items()):
        group = results[results.method == method]
        axes[0, col].set_title(name)
        for row, (metric, ylabel) in enumerate((("f1", "F1 на тесте"), ("loss", "Log loss на обучении"))):
            ax = axes[row, col]
            for rate, series in group.groupby("rate"):
                ax.plot(series.iterations, series[metric], "o-", label=f"α = {rate:g}")
            ax.set(xscale="log", xticks=ITERATIONS, xticklabels=ITERATIONS)
            if col == 0:
                ax.set_ylabel(ylabel)
            ax.grid(alpha=0.3)
        axes[1, col].set_xlabel("Число итераций")
    axes[0, 0].legend()
    fig.savefig(directory / "hyperparameters.svg")
    plt.close(fig)

    best = results.sort_values(["f1", "iterations"], ascending=[False, True]).iloc[0]
    matrix = np.array([[best.TN, best.FP], [best.FN, best.TP]], dtype=int)
    fig, ax = plt.subplots(figsize=(3.7, 3.6), layout="constrained")
    image = ax.imshow(matrix, cmap="Blues", vmin=0, vmax=matrix.max() * 1.1)
    ax.set(
        title="Матрица ошибок на тестовой выборке",
        xlabel="Прогноз", ylabel="Факт", xticks=[0, 1], yticks=[0, 1],
    )
    ax.title.set_fontsize(11)
    ax.tick_params(length=0)
    for (row, column), count in np.ndenumerate(matrix):
        ax.text(column, row, count, ha="center", va="center", fontsize=14,
                color="white" if image.norm(count) > 0.6 else "#172331")
    fig.savefig(directory / "confusion_matrix.svg")
    plt.close(fig)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument(
        "--plots", type=Path, default=BASE_DIR / "plots",
        help="Папка для SVG-графиков (по умолчанию plots рядом со скриптом)",
    )
    args = parser.parse_args()

    data = pd.read_csv(DATA_PATH)
    stats = describe_data(data)
    x_train, x_test, y_train, y_test = prepare_data(data)
    results = run_experiments(x_train, x_test, y_train, y_test)

    print("Описательная статистика")
    print(stats.round(2).to_string())
    print("\nПропуски по столбцам")
    print(data.isna().sum().to_string())
    print(f"\nОбучение: {len(y_train)} строк, выжили: {y_train.sum()}")
    print(f"Тест: {len(y_test)} строк, выжили: {y_test.sum()}")
    print("\nРезультаты перебора")
    print(results.round(4).to_string(index=False))
    save_plots(data, stats, results, args.plots)


if __name__ == "__main__":
    main()
