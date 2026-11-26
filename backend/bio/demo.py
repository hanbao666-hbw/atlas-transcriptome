"""内置示例表达矩阵（离线、可复现）。

模拟一个小型 RNA-seq 实验：240 个基因 × 12 个样本（6 对照 / 6 处理），
数据为 log2 表达量。其中植入 85 个真实差异基因：
  · 45 个上调，集中在细胞周期、DNA 修复与炎症主题；
  · 40 个下调，集中在氧化磷酸化与脂肪酸代谢主题。
这样一键载入后，火山图、热图与 GO/KEGG 富集都能呈现清晰、可解释的结果。
"""

import random

from .annotations import THEMES

DEMO_NAME = "示例矩阵 · Liver transcriptome"
DEMO_DESCRIPTION = "小鼠肝脏示例：240 个基因 × 12 个样本，内置 85 个差异基因"


def _gene_order():
    return [gene for theme in THEMES for gene in theme["genes"]]


def build_demo():
    rng = random.Random(20260126)
    genes = _gene_order()
    control = [f"Control_{index}" for index in range(1, 7)]
    treatment = [f"Treatment_{index}" for index in range(1, 7)]
    samples = control + treatment
    n_control = len(control)

    theme_map = {theme["key"]: theme for theme in THEMES}
    effects = {}
    for key, count in (("cell_cycle", 24), ("dna_repair", 12), ("inflammation", 9)):
        for gene in theme_map[key]["genes"][:count]:
            effects[gene] = rng.uniform(1.4, 3.2)
    for key, count in (("oxphos", 24), ("fatty_acid", 16)):
        for gene in theme_map[key]["genes"][:count]:
            effects[gene] = -rng.uniform(1.6, 3.0)

    values = []
    for gene in genes:
        base = rng.uniform(5.4, 11.6)
        noise = rng.uniform(0.34, 0.62)
        row = []
        for index in range(len(samples)):
            effect = effects.get(gene, 0.0) if index >= n_control else 0.0
            row.append(round(base + effect + rng.gauss(0.0, noise) + rng.gauss(0.0, 0.08), 3))
        values.append(row)

    flat = [value for row in values for value in row]
    report = {
        "gene_count": len(genes),
        "sample_count": len(samples),
        "missing_cells": 0,
        "invalid_cells": 0,
        "skipped_rows": 0,
        "duplicate_ids": 0,
        "zero_variance_genes": 0,
        "scale": "log2",
        "transformed": False,
        "min": round(min(flat), 3),
        "max": round(max(flat), 3),
        "mean": round(sum(flat) / len(flat), 3),
        "delimiter": "内置",
        "warnings": [],
        "warning_count": 0,
    }

    return {
        "name": DEMO_NAME,
        "description": DEMO_DESCRIPTION,
        "genes": genes,
        "samples": samples,
        "values": values,
        "groups": [
            {"name": "Control", "samples": control},
            {"name": "Treatment", "samples": treatment},
        ],
        "scale": "log2",
        "storage_scale": "log2",
        "report": report,
        "demo": {"true_de": len(effects), "genes": sorted(effects)},
    }
