"""Лабораторная 3. Линейная регрессия методом наименьших квадратов."""

import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE_DIR, "Student_Performance.csv")
PLOTS_DIR = os.path.join(BASE_DIR, "plots")
os.makedirs(PLOTS_DIR, exist_ok=True)

TARGET = "Performance Index"
FEATURES = [
    "Hours Studied",
    "Previous Scores",
    "Extracurricular Activities",
    "Sleep Hours",
    "Sample Question Papers Practiced",
]

MODELS = {
    "Модель 1. Все признаки": FEATURES,
    "Модель 2. Часы учёбы и прошлые баллы": [
        "Hours Studied",
        "Previous Scores",
    ],
    "Модель 3. Сон, кружки и пробники": [
        "Sleep Hours",
        "Extracurricular Activities",
        "Sample Question Papers Practiced",
    ],
    "Бонус. Все признаки и синтетический": FEATURES + ["Study x Previous"],
}


def load_data():
    # 10 000 студентов, пять признаков и индекс успеваемости.
    df = pd.read_csv(DATA_PATH)
    # Категориальный признак: Yes/No -> 1/0
    df["Extracurricular Activities"] = (
        df["Extracurricular Activities"] == "Yes"
    ).astype(float)
    # Синтетический признак: взаимодействие часов учёбы и прошлых баллов
    df["Study x Previous"] = df["Hours Studied"] * df["Previous Scores"]
    return df


def save_statistics(df):
    # Число строк, среднее, отклонение, минимум, квантили и максимум.
    cols = FEATURES + [TARGET]
    stats = df[cols].describe(percentiles=[0.25, 0.5, 0.75, 0.9])
    stats.to_csv(os.path.join(PLOTS_DIR, "stats.csv"))
    print("Статистика:")
    print(stats.round(3))
    print("\nПропуски:")
    print(df[cols].isna().sum())
    return stats


def save_plots(df):
    cols = [
        "Hours Studied",
        "Previous Scores",
        "Sleep Hours",
        "Sample Question Papers Practiced",
        "Extracurricular Activities",
        TARGET,
    ]

    # Гистограммы: как распределён каждый столбец.
    fig, axes = plt.subplots(2, 3, figsize=(12, 7))
    for ax, col in zip(axes.ravel(), cols):
        ax.hist(df[col], bins=20, color="#4C78A8", edgecolor="white")
        ax.set_title(col)
    fig.suptitle("Распределения признаков")
    fig.tight_layout()
    fig.savefig(os.path.join(PLOTS_DIR, "histograms.png"), dpi=120)
    plt.close(fig)

    small_cols = [
        "Hours Studied",
        "Sleep Hours",
        "Sample Question Papers Practiced",
        "Extracurricular Activities",
    ]
    small_labels = ["Часы учёбы", "Сон", "Пробники", "Кружки"]
    score_cols = ["Previous Scores", TARGET]
    score_labels = ["Прошлые баллы", "Индекс"]
    # Ящики с усами на двух осях: баллы 10–100, остальные признаки около 0–9.
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    axes[0].boxplot([df[col] for col in small_cols], tick_labels=small_labels)
    axes[0].set_title("Признаки со шкалой 0–9")
    axes[1].boxplot([df[col] for col in score_cols], tick_labels=score_labels)
    axes[1].set_title("Баллы")
    fig.suptitle("Ящик с усами: минимум, квантили и максимум")
    fig.tight_layout()
    fig.savefig(os.path.join(PLOTS_DIR, "boxplots.png"), dpi=120)
    plt.close(fig)

    # Пирсон каждого признака с индексом. corr() без аргумента считает именно его.
    # Связь индекса с самим собой равна 1, её убираем.
    corr = df[cols].corr()[TARGET].drop(TARGET).sort_values()
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.barh(corr.index, corr.values, color="#F58518")
    ax.set_xlim(-0.05, 1)
    ax.set_xlabel("Корреляция Пирсона с Performance Index")
    ax.set_title("Связь признаков с целевой переменной")
    fig.tight_layout()
    fig.savefig(os.path.join(PLOTS_DIR, "correlation.png"), dpi=120)
    plt.close(fig)


def train_test_split(df, test_size=0.2, seed=42):
    # Случайные 80/20. Зерно 42 фиксирует разбиение при повторном запуске.
    rng = np.random.default_rng(seed)
    idx = rng.permutation(len(df))
    n_test = int(len(df) * test_size)
    test_idx = idx[:n_test]
    train_idx = idx[n_test:]
    return df.iloc[train_idx].reset_index(drop=True), df.iloc[test_idx].reset_index(
        drop=True
    )


def standardize(train_x, test_x):
    """Z-нормировка. Среднее и СКО считаются только по обучающей выборке."""
    mean = train_x.mean(axis=0)
    std = train_x.std(axis=0, ddof=0)
    std = np.where(std == 0, 1.0, std)
    return (train_x - mean) / std, (test_x - mean) / std


def add_intercept(x):
    # Столбец единиц: свободный член β0, прогноз при нулевых признаках.
    return np.column_stack([np.ones(len(x)), x])


def fit_ols(x, y):
    """МНК: beta = (X^T X)^{-1} X^T y."""
    return np.linalg.solve(x.T @ x, x.T @ y)


def r2_score(y_true, y_pred):
    # Доля разброса y, которую объяснила модель. 1 — точное совпадение, 0 — не лучше среднего.
    ss_res = np.sum((y_true - y_pred) ** 2)
    ss_tot = np.sum((y_true - y_true.mean()) ** 2)
    return 1.0 - ss_res / ss_tot


def run_model(name, features, train_df, test_df):
    # Нормировка по обучению, затем коэффициенты нормальным уравнением.
    # Индекс не нормируется: прогноз остаётся в пунктах.
    x_train, x_test = standardize(
        train_df[features].to_numpy(dtype=float),
        test_df[features].to_numpy(dtype=float),
    )
    x_train = add_intercept(x_train)
    x_test = add_intercept(x_test)
    y_train = train_df[TARGET].to_numpy(dtype=float)
    y_test = test_df[TARGET].to_numpy(dtype=float)

    beta = fit_ols(x_train, y_train)
    # Прогноз — скалярное произведение строки признаков на коэффициенты.
    pred_train = x_train @ beta
    pred_test = x_test @ beta

    result = {
        "name": name,
        "features": features,
        "beta": beta,
        "r2_train": r2_score(y_train, pred_train),
        "r2_test": r2_score(y_test, pred_test),
        "y_test": y_test,
        "pred_test": pred_test,
    }
    print(f"\n{name}")
    print("  признаки:", ", ".join(features))
    print(f"  свободный член: {beta[0]:.4f}")
    for feature, coef in zip(features, beta[1:]):
        print(f"  {feature}: {coef:.4f}")
    print(f"  R2 train: {result['r2_train']:.4f}")
    print(f"  R2 test:  {result['r2_test']:.4f}")
    return result


def save_results_plot(results):
    names = [item["name"].split(". ")[0] for item in results]
    values = [item["r2_test"] for item in results]
    fig, ax = plt.subplots(figsize=(8, 4))
    bars = ax.bar(names, values, color=["#4C78A8", "#54A24B", "#E45756", "#B279A2"])
    ax.axhline(0, color="black", linewidth=0.6)
    ax.set_ylim(-0.12, 1.15)
    ax.set_ylabel("R² на тесте")
    ax.set_title("Сравнение моделей")
    for bar, value in zip(bars, values):
        offset = 0.03 if value >= 0 else -0.06
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            value + offset,
            f"{value:.3f}",
            ha="center",
            va="bottom" if value >= 0 else "top",
        )
    fig.tight_layout()
    fig.savefig(os.path.join(PLOTS_DIR, "models_r2.png"), dpi=120)
    plt.close(fig)

    # Лучшая из трёх обязательных моделей. Бонус в сравнение графика не входит.
    best = max(results[:3], key=lambda item: item["r2_test"])
    fig, ax = plt.subplots(figsize=(5, 5))
    ax.scatter(best["y_test"], best["pred_test"], s=8, alpha=0.4, color="#4C78A8")
    limits = [10, 100]
    ax.plot(limits, limits, color="#E45756", linewidth=1)
    ax.set_xlabel("Факт")
    ax.set_ylabel("Прогноз")
    ax.set_title(best["name"])
    fig.tight_layout()
    fig.savefig(os.path.join(PLOTS_DIR, "pred_vs_actual.png"), dpi=120)
    plt.close(fig)


def main():
    # Сначала описание данных, потом обучение четырёх моделей на одном разбиении.
    df = load_data()
    print(f"Размер датасета: {df.shape[0]} строк, {df.shape[1]} столбцов")
    save_statistics(df)
    save_plots(df)

    train_df, test_df = train_test_split(df)
    print(f"\nОбучающая выборка: {len(train_df)}")
    print(f"Тестовая выборка: {len(test_df)}")

    results = [
        run_model(name, features, train_df, test_df) for name, features in MODELS.items()
    ]
    save_results_plot(results)

    rows = pd.DataFrame(
        {
            "model": [item["name"] for item in results],
            "r2_train": [item["r2_train"] for item in results],
            "r2_test": [item["r2_test"] for item in results],
        }
    )
    rows.to_csv(os.path.join(PLOTS_DIR, "metrics.csv"), index=False)
    print("\nГрафики и таблицы сохранены в", PLOTS_DIR)


if __name__ == "__main__":
    main()
