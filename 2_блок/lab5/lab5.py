import csv
import math
import random
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path


BASE = Path(__file__).resolve().parent
SEED = 42
SUCCESS_GRADE = 3


@dataclass
class Node:
    count: int
    positives: int
    feature: str | None = None
    ratio: float = 0.0
    children: dict[str, 'Node'] = field(default_factory=dict)

    @property
    def probability(self):
        return self.positives / self.count


def entropy(counts):
    total = sum(counts)
    return -sum((count / total) * math.log2(count / total)
                for count in counts if count)


def partition(rows, feature):
    groups = {}
    for values, label in rows:
        groups.setdefault(values[feature], []).append((values, label))
    return groups


def gain_ratio(groups):
    sizes = [len(group) for group in groups.values()]
    split_info = entropy(sizes)
    if split_info == 0:
        return 0.0

    total = sum(sizes)
    positives = sum(label for group in groups.values() for _, label in group)
    conditional = 0.0
    for group in groups.values():
        positive = sum(label for _, label in group)
        conditional += len(group) / total * entropy([positive, len(group) - positive])
    gain = entropy([positives, total - positives]) - conditional
    return max(0.0, gain) / split_info


def build_tree(rows, features):
    node = Node(len(rows), sum(label for _, label in rows))
    if node.positives in (0, node.count):
        return node

    best_groups = {}
    for feature in features:
        groups = partition(rows, feature)
        if len(groups) < 2:
            continue
        ratio = gain_ratio(groups)
        if node.feature is None or ratio > node.ratio:
            node.feature, node.ratio, best_groups = feature, ratio, groups

    if node.feature is not None:
        remaining = [feature for feature in features if feature != node.feature]
        for value, group in sorted(best_groups.items()):
            node.children[value] = build_tree(group, remaining)
    return node


def predict(node, values):
    while node.feature is not None:
        child = node.children.get(values.get(node.feature))
        if child is None:
            break
        node = child
    return node.probability


def load_data(path):
    with path.open(encoding='utf-8-sig', newline='') as source:
        reader = csv.DictReader(source)
        features = [name for name in reader.fieldnames if name not in {'STUDENT ID', 'GRADE'}]
        rows = []
        for row in reader:
            values = {name: row[name] for name in features}
            if not all(values.values()):
                raise ValueError('Обнаружен пропуск в признаках.')
            grade = int(row['GRADE'])
            if not 0 <= grade <= 7:
                raise ValueError(f'Оценка вне диапазона 0–7: {grade}')
            rows.append((values, int(grade >= SUCCESS_GRADE)))
    return rows, features


def split_data(rows):
    rng = random.Random(SEED)
    train, test = [], []
    for label in (0, 1):
        group = [row for row in rows if row[1] == label]
        rng.shuffle(group)
        test_count = round(len(group) * 0.2)
        test.extend(group[:test_count])
        train.extend(group[test_count:])
    return train, test


def metrics(labels, scores):
    counts = Counter((label, int(score >= 0.5)) for label, score in zip(labels, scores))
    tn, fp, fn, tp = (counts[pair] for pair in [(0, 0), (0, 1), (1, 0), (1, 1)])
    accuracy = (tp + tn) / len(labels)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    return tn, fp, fn, tp, accuracy, precision, recall


def curves(labels, scores):
    positives = sum(labels)
    negatives = len(labels) - positives
    if not positives or not negatives:
        raise ValueError('Для ROC и PR необходимы оба класса.')

    groups = {}
    for label, score in zip(labels, scores):
        groups.setdefault(score, []).append(label)

    roc, pr = [(0, 0)], [(0, 1)]
    tp = fp = 0
    for score in sorted(groups, reverse=True):
        group = groups[score]
        tp += sum(group)
        fp += len(group) - sum(group)
        recall = tp / positives
        roc.append((fp / negatives, recall))
        pr.append((recall, tp / (tp + fp)))
    return roc, pr


def area(points):
    return sum((x2 - x1) * (y1 + y2) / 2
               for (x1, y1), (x2, y2) in zip(points, points[1:]))


def save_curve(path, title, xlabel, ylabel, points, baseline, baseline_label):
    left, top, width, height = 80, 62, 510, 325

    def coordinates(point):
        x, y = point
        return f'{left + x * width:.2f},{top + (1 - y) * height:.2f}'

    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 480" role="img">',
        f'<title>{title}, AUC = {area(points):.4f}</title>',
        '<rect width="640" height="480" fill="white"/>',
        '<g font-family="Arial, sans-serif" fill="#182638">',
        f'<text x="320" y="34" text-anchor="middle" font-size="20">{title} · AUC = {area(points):.4f}</text>',
    ]
    bottom = top + height
    for step in range(6):
        value = step / 5
        x, y = left + value * width, top + (1 - value) * height
        svg.extend([
            f'<path d="M {x} {top} V {bottom} M {left} {y} H {left + width}" stroke="#dce4ed"/>',
            f'<text x="{x}" y="{bottom + 22}" text-anchor="middle">{value:.1f}</text>',
            f'<text x="{left - 12}" y="{y + 5}" text-anchor="end">{value:.1f}</text>',
        ])
    svg.extend([
        f'<path d="M {left} {top} V {bottom} H {left + width}" fill="none" stroke="#182638"/>',
        f'<text x="335" y="438" text-anchor="middle">{xlabel}</text>',
        f'<text x="23" y="225" text-anchor="middle" transform="rotate(-90 23 225)">{ylabel}</text>',
        f'<polyline points="{" ".join(map(coordinates, baseline))}" fill="none" stroke="#64748b" stroke-width="2" stroke-dasharray="7 5"/>',
        f'<polyline points="{" ".join(map(coordinates, points))}" fill="none" stroke="#1765bd" stroke-width="3" stroke-linejoin="round"/>',
    ])
    for point in points:
        x, y = coordinates(point).split(',')
        svg.append(f'<circle cx="{x}" cy="{y}" r="3.5" fill="#1765bd"/>')
    svg.extend([
        '<path d="M 143 460 H 176" stroke="#64748b" stroke-width="2" stroke-dasharray="7 5"/>',
        f'<text x="186" y="465" font-size="13">{baseline_label}</text>',
        '</g></svg>',
    ])
    path.write_text('\n'.join(svg), encoding='utf-8')


def main():
    rows, all_features = load_data(BASE / 'students.csv')
    features = random.Random(SEED).sample(all_features, math.isqrt(len(all_features)))
    train, test = split_data(rows)
    tree = build_tree(train, features)

    print(f'Признаки: {", ".join(features)}')
    print(f'Размеры: train = {len(train)}, test = {len(test)}')
    print(f'Корень: {tree.feature}, Gain Ratio = {tree.ratio:.6f}, ветвей: {len(tree.children)}')

    labels = [label for _, label in test]
    scores = [predict(tree, values) for values, _ in test]
    tn, fp, fn, tp, accuracy, precision, recall = metrics(labels, scores)
    roc, pr = curves(labels, scores)
    print(f'TN={tn}, FP={fp}, FN={fn}, TP={tp}')
    print(f'Accuracy={accuracy:.6f}, Precision={precision:.6f}, Recall={recall:.6f}')
    print(f'ROC AUC={area(roc):.6f}, PR AUC={area(pr):.6f}')

    plots = BASE / 'plots'
    plots.mkdir(exist_ok=True)
    prevalence = sum(labels) / len(labels)
    save_curve(plots / 'roc.svg', 'ROC на тестовой выборке', 'False Positive Rate', 'True Positive Rate',
               roc, [(0, 0), (1, 1)], 'Случайное ранжирование')
    save_curve(plots / 'pr.svg', 'Precision–Recall на тестовой выборке', 'Recall', 'Precision',
               pr, [(0, prevalence), (1, prevalence)], f'Доля класса 1 = {prevalence:.3f}')


if __name__ == '__main__':
    main()
