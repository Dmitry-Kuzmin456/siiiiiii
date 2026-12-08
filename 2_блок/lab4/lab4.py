"""Лабораторная 4. Классификация методом k ближайших соседей."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "diabetes.csv"
PLOTS_DIR = BASE_DIR / "plots"
PLOTS_DIR.mkdir(exist_ok=True)

TARGET = "Outcome"
FEATURES = [
    "Pregnancies", "Glucose", "BloodPressure", "SkinThickness",
    "Insulin", "BMI", "Pedigree", "Age",
]
# В этих измерениях ноль физически невозможен и обозначает пропуск.
ZERO_AS_MISSING = ["Glucose", "BloodPressure", "SkinThickness", "Insulin", "BMI"]
FIXED_FEATURES = ["Glucose", "BMI", "Age"]
K_VALUES = [3, 5, 10]
SEED = 42


def load_data():
    df = pd.read_csv(DATA_PATH)
    for column in ZERO_AS_MISSING:
        df[column] = df[column].replace(0, np.nan)
    return df


def save_statistics(df):
    stats = df[FEATURES + [TARGET]].describe(percentiles=[0.25, 0.5, 0.75, 0.9])
    stats.to_csv(PLOTS_DIR / "stats.csv")
    missing = df[FEATURES + [TARGET]].isna().sum()
    missing.rename("missing_count").to_csv(PLOTS_DIR / "missing.csv")

    # Та же сводка в графическом виде, как требуется в задании.
    shown = stats.T.round(2)
    fig, ax = plt.subplots(figsize=(12, 4.5))
    ax.axis("off")
    table = ax.table(
        cellText=shown.values,
        rowLabels=shown.index,
        colLabels=shown.columns,
        cellLoc="center",
        loc="center",
    )
    table.auto_set_font_size(False)
    table.set_fontsize(8)
    table.scale(1, 1.55)
    ax.set_title("Статистика после замены некорректных нулей на пропуски", pad=18)
    fig.tight_layout()
    fig.savefig(PLOTS_DIR / "statistics.png", dpi=160, bbox_inches="tight")
    plt.close(fig)

    fig, axes = plt.subplots(2, 4, figsize=(13, 6))
    for ax, column in zip(axes.ravel(), FEATURES):
        ax.hist(df[column].dropna(), bins=20, color="#4C78A8", edgecolor="white")
        ax.set_title(column)
    fig.suptitle("Распределения признаков")
    fig.tight_layout()
    fig.savefig(PLOTS_DIR / "histograms.png", dpi=120)
    plt.close(fig)

    # Три оси заданы заранее; строки с пропусками на этих осях исключены только из графика.
    visible = df[["Glucose", "BMI", "Age", TARGET]].dropna()
    fig = plt.figure(figsize=(8, 6))
    ax = fig.add_subplot(111, projection="3d")
    for outcome, color, label in [(0, "#4C78A8", "Outcome = 0"),
                                  (1, "#E45756", "Outcome = 1")]:
        part = visible[visible[TARGET] == outcome]
        ax.scatter(part["Glucose"], part["BMI"], part["Age"],
                   s=13, alpha=0.65, color=color, label=label)
    ax.set_xlabel("Glucose")
    ax.set_ylabel("BMI")
    ax.set_zlabel("Age")
    ax.set_title("3D-визуализация признаков")
    ax.legend()
    fig.tight_layout()
    fig.savefig(PLOTS_DIR / "features_3d.png", dpi=140)
    plt.close(fig)
    return stats, missing


def train_test_split(df, test_size=0.2, seed=SEED):
    """Разбить каждый класс отдельно, чтобы доли классов сохранились."""
    rng = np.random.default_rng(seed)
    train_ids, test_ids = [], []
    for outcome in (0, 1):
        ids = rng.permutation(np.flatnonzero(df[TARGET].to_numpy() == outcome))
        n_test = round(len(ids) * test_size)
        test_ids.extend(ids[:n_test])
        train_ids.extend(ids[n_test:])
    return df.iloc[rng.permutation(train_ids)], df.iloc[rng.permutation(test_ids)]


def prepare_features(train_df, test_df, features):
    """Медианы и параметры масштабирования берутся только из обучения."""
    train = train_df[features].copy()
    test = test_df[features].copy()
    medians = train.median()
    train = train.fillna(medians).to_numpy(dtype=float)
    test = test.fillna(medians).to_numpy(dtype=float)
    mean = train.mean(axis=0)
    std = train.std(axis=0)
    std[std == 0] = 1.0
    return (train - mean) / std, (test - mean) / std


def predict_knn(x_train, y_train, x_test, k):
    """Евклидово расстояние и голосование k соседей, только NumPy."""
    predictions = []
    for row in x_test:
        distances = np.sqrt(np.sum((x_train - row) ** 2, axis=1))
        nearest = np.argsort(distances)[:k]
        votes = np.bincount(y_train[nearest], minlength=2)
        predictions.append(np.argmax(votes))  # При ничьей выбирается класс 0.
    return np.asarray(predictions, dtype=int)


def confusion_matrix(y_true, y_pred):
    matrix = np.zeros((2, 2), dtype=int)
    for actual, predicted in zip(y_true, y_pred):
        matrix[actual, predicted] += 1
    return matrix


def evaluate(df):
    train_df, test_df = train_test_split(df)
    rng = np.random.default_rng(SEED)
    # Случайный набор не пересекается с заранее выбранным фиксированным.
    random_candidates = [feature for feature in FEATURES if feature not in FIXED_FEATURES]
    random_features = list(rng.choice(random_candidates, size=3, replace=False))
    models = {
        "Случайные признаки": random_features,
        "Фиксированные признаки": FIXED_FEATURES,
    }
    y_train = train_df[TARGET].to_numpy(dtype=int)
    y_test = test_df[TARGET].to_numpy(dtype=int)
    rows, matrices = [], []

    for name, features in models.items():
        x_train, x_test = prepare_features(train_df, test_df, features)
        for k in K_VALUES:
            y_pred = predict_knn(x_train, y_train, x_test, k)
            matrix = confusion_matrix(y_test, y_pred)
            tn, fp, fn, tp = matrix.ravel()
            rows.append({
                "model": name,
                "features": ", ".join(features),
                "k": k,
                "accuracy": (tp + tn) / len(y_test),
                "precision": tp / (tp + fp) if tp + fp else 0.0,
                "recall": tp / (tp + fn) if tp + fn else 0.0,
                "tn": tn, "fp": fp, "fn": fn, "tp": tp,
            })
            matrices.append((name, k, matrix))

    results = pd.DataFrame(rows)
    results.to_csv(PLOTS_DIR / "metrics.csv", index=False)
    save_results_plots(results, matrices)
    return train_df, test_df, results


def save_results_plots(results, matrices):
    fig, ax = plt.subplots(figsize=(8, 4))
    for name, group in results.groupby("model", sort=False):
        ax.plot(group["k"], group["accuracy"], marker="o", label=name)
    ax.set_xticks(K_VALUES)
    ax.set_ylim(0, 1)
    ax.set_xlabel("Число соседей k")
    ax.set_ylabel("Accuracy на тесте")
    ax.set_title("Сравнение моделей k-NN")
    ax.grid(alpha=0.25)
    ax.legend()
    fig.tight_layout()
    fig.savefig(PLOTS_DIR / "models_accuracy.png", dpi=140)
    plt.close(fig)

    fig, axes = plt.subplots(2, len(K_VALUES), figsize=(11, 7))
    max_count = max(m.max() for _, _, m in matrices)
    for ax, (name, k, matrix) in zip(axes.ravel(), matrices):
        ax.imshow(matrix, cmap="Blues", vmin=0, vmax=max_count)
        for (i, j), value in np.ndenumerate(matrix):
            ax.text(j, i, str(value), ha="center", va="center",
                    color="white" if value > max_count / 2 else "black")
        ax.set_xticks([0, 1], ["0", "1"])
        ax.set_yticks([0, 1], ["0", "1"])
        ax.set_xlabel("Прогноз")
        ax.set_ylabel("Факт")
        ax.set_title(f"{name}, k={k}", fontsize=9)
    fig.suptitle("Матрицы ошибок на тестовой выборке")
    fig.tight_layout()
    fig.savefig(PLOTS_DIR / "confusion_matrices.png", dpi=140)
    plt.close(fig)


def main():
    df = load_data()
    stats, missing = save_statistics(df)
    train_df, test_df, results = evaluate(df)
    print(f"Данные: {len(df)} строк, {len(FEATURES)} признаков")
    print(f"Обучение: {len(train_df)}, тест: {len(test_df)}")
    print("Пропуски после замены некорректных нулей:\n", missing.to_string())
    print("\nСтатистика:\n", stats.round(2).to_string())
    print("\nРезультаты:\n", results.round(3).to_string(index=False))
    print("\nФайлы сохранены в", PLOTS_DIR)


if __name__ == "__main__":
    main()
