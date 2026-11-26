"""差异表达分析：log2 fold change + Welch t 检验 + BH 校正。"""

from .annotations import theme_of
from .stats import bh_adjust, mean, sd, welch_ttest


def _indices(dataset, group_name):
    samples = dataset["samples"]
    for group in dataset["groups"]:
        if group["name"] == group_name:
            try:
                return [samples.index(sample) for sample in group["samples"]]
            except ValueError:
                break
    raise ValueError(f"分组 {group_name} 不在当前数据集中")


def group_means(dataset):
    samples = dataset["samples"]
    values = dataset["values"]
    return [
        {
            "name": group["name"],
            "samples": group["samples"],
            "mean": [
                round(mean([values[i][samples.index(sample)] for sample in group["samples"]]), 3)
                for i in range(len(dataset["genes"]))
            ],
        }
        for group in dataset["groups"]
    ]


def differential_expression(dataset, control, treatment, log2fc=1.0, q_threshold=0.05):
    if control == treatment:
        raise ValueError("对照组与处理组不能相同")

    control_idx = _indices(dataset, control)
    treatment_idx = _indices(dataset, treatment)
    if len(control_idx) < 2 or len(treatment_idx) < 2:
        raise ValueError("每组至少需要 2 个样本才能进行 t 检验")

    genes = dataset["genes"]
    values = dataset["values"]
    results = []

    for row, gene in enumerate(genes):
        control_values = [values[row][i] for i in control_idx]
        treatment_values = [values[row][i] for i in treatment_idx]
        test = welch_ttest(control_values, treatment_values)
        control_mean = mean(control_values)
        treatment_mean = mean(treatment_values)

        results.append(
            {
                "gene": gene,
                "control_mean": round(control_mean, 3),
                "treatment_mean": round(treatment_mean, 3),
                "control_sd": round(sd(control_values), 3),
                "treatment_sd": round(sd(treatment_values), 3),
                "log2fc": round(treatment_mean - control_mean, 3),
                "t": round(test["t"], 3),
                "df": round(test["df"], 2),
                "p": test["p"],
                "theme": theme_of(gene),
            }
        )

    qvalues = bh_adjust([item["p"] for item in results])
    for item, qvalue in zip(results, qvalues):
        item["q"] = qvalue

    up = down = 0
    for item in results:
        significant = item["q"] <= q_threshold and abs(item["log2fc"]) >= log2fc
        item["significant"] = significant
        if significant and item["log2fc"] > 0:
            item["direction"] = "up"
            up += 1
        elif significant and item["log2fc"] < 0:
            item["direction"] = "down"
            down += 1
        else:
            item["direction"] = "ns"

    results.sort(key=lambda item: (item["q"], -abs(item["log2fc"])))
    for rank, item in enumerate(results, start=1):
        item["rank"] = rank

    return {
        "genes": results,
        "summary": {
            "total": len(results),
            "up": up,
            "down": down,
            "ns": len(results) - up - down,
            "significant": up + down,
        },
        "thresholds": {"log2fc": log2fc, "q": q_threshold},
        "groups": {"control": control, "treatment": treatment},
        "scale": "log2",
    }


def significant_genes(result, direction="all"):
    genes = result["genes"]
    if direction == "up":
        return [item["gene"] for item in genes if item["direction"] == "up"]
    if direction == "down":
        return [item["gene"] for item in genes if item["direction"] == "down"]
    return [item["gene"] for item in genes if item["direction"] in ("up", "down")]


def top_genes(result, limit=40):
    ranked = [item["gene"] for item in result["genes"] if item["direction"] in ("up", "down")]
    if len(ranked) < limit:
        ranked += [
            item["gene"]
            for item in result["genes"]
            if item["direction"] == "ns" and item["gene"] not in ranked
        ]
    return ranked[:limit]
