"""样本层面的表达模式：PCA 降维、样本相关性、差异基因热图与表达轮廓。"""

from .stats import mean, pca_scores, pearson, sd, variance

MAX_PCA_SAMPLES = 60
MAX_PCA_GENES = 500
MAX_CORR_GENES = 500
MAX_HEATMAP_GENES = 40


def _group_map(dataset):
    mapping = {}
    for group in dataset["groups"]:
        for sample in group["samples"]:
            mapping[sample] = group["name"]
    return mapping


def _zscore(row):
    m = mean(row)
    s = sd(row)
    if s < 1e-9:
        return [0.0 for _ in row]
    return [(value - m) / s for value in row]


def sample_patterns(dataset, genes=None, max_genes=MAX_HEATMAP_GENES):
    samples = dataset["samples"]
    values = dataset["values"]
    genes = dataset["genes"]
    n_samples = len(samples)
    n_genes = len(genes)
    group_map = _group_map(dataset)

    variances = [variance(values[i]) for i in range(n_genes)]
    variable_order = sorted(range(n_genes), key=lambda i: -variances[i])

    # ---------------- PCA（取高变基因，最多 60 个样本）
    pca_sample_idx = list(range(min(n_samples, MAX_PCA_SAMPLES)))
    pca_gene_idx = variable_order[: min(MAX_PCA_GENES, n_genes)]
    matrix = [[values[gene][sample] for gene in pca_gene_idx] for sample in pca_sample_idx]
    pca = pca_scores(matrix, components=2)

    points = [
        {
            "name": samples[index],
            "group": group_map.get(samples[index], "Group"),
            "x": round(pca["scores"][row][0], 3),
            "y": round(pca["scores"][row][1], 3),
        }
        for row, index in enumerate(pca_sample_idx)
    ]

    # 让处理组尽量落在 PC1 正方向，便于阅读
    treatment_points = [point for point in points if point["group"].lower().startswith(("treat", "case", "tumor", "mut", "ko", "drug"))]
    if treatment_points:
        if sum(point["x"] for point in treatment_points) / len(treatment_points) < 0:
            for point in points:
                point["x"] = -point["x"]

    # ---------------- 样本相关性
    corr_sample_idx = list(range(min(n_samples, MAX_PCA_SAMPLES)))
    corr_gene_idx = variable_order[: min(MAX_CORR_GENES, n_genes)]
    vectors = [
        [values[gene][sample] for gene in corr_gene_idx]
        for sample in corr_sample_idx
    ]
    correlations = []
    for vector in vectors:
        correlations.append([round(pearson(vector, other), 4) for other in vectors])

    # ---------------- 热图（差异基因优先）
    available = {gene: index for index, gene in enumerate(genes)}
    selected = [gene for gene in dict.fromkeys(genes or []) if gene in available][:max_genes]
    if not selected:
        selected = [genes[index] for index in variable_order[:max_genes]]

    z_rows = []
    raw_rows = []
    for gene in selected:
        row = values[available[gene]]
        z_rows.append([round(value, 3) for value in _zscore(row)])
        raw_rows.append([round(value, 3) for value in row])

    profiles = [
        {"gene": gene, "values": raw_rows[index]}
        for index, gene in enumerate(selected[:6])
    ]

    return {
        "pca": {
            "points": points,
            "explained": [round(value * 100, 2) for value in pca["explained"][:2]],
            "gene_count": len(pca_gene_idx),
            "sample_count": len(pca_sample_idx),
        },
        "correlation": {
            "samples": [samples[index] for index in corr_sample_idx],
            "groups": [group_map.get(samples[index], "Group") for index in corr_sample_idx],
            "values": correlations,
        },
        "heatmap": {
            "genes": selected,
            "samples": samples,
            "groups": [group_map.get(sample, "Group") for sample in samples],
            "z": z_rows,
            "raw": raw_rows,
        },
        "profiles": profiles,
    }
