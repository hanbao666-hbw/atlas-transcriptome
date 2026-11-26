"""表达矩阵解析与校验。

支持 CSV / TSV：第一行为表头（第一个单元格为基因列名），第一列为基因 ID，
其余每列为样本。返回带样本分组推断与质量报告的结构化数据集。
"""

import csv
import math
import re

MAX_GENES = 4000
MAX_SAMPLES = 200


def _detect_delimiter(header_line):
    for candidate in ("\t", ",", ";"):
        if candidate in header_line:
            return candidate
    return ","


def infer_groups(samples):
    """从样本名推断分组：按首个分隔符前的前缀聚合，如 Control_1 → Control。"""
    prefixes = []
    for name in samples:
        parts = [p for p in re.split(r"[_\-\s\.]+", name) if p]
        prefixes.append(parts[0] if len(parts) > 1 else name)

    counts = {}
    for prefix in prefixes:
        counts[prefix] = counts.get(prefix, 0) + 1

    if len(counts) >= 2 and all(count >= 2 for count in counts.values()):
        order = list(dict.fromkeys(prefixes))
        return [
            {"name": prefix, "samples": [s for s, p in zip(samples, prefixes) if p == prefix]}
            for prefix in order
        ]
    return [{"name": "全部样本", "samples": list(samples)}]


def _to_float(cell):
    text = str(cell).strip().replace(",", "")
    if not text:
        return None
    try:
        value = float(text)
    except ValueError:
        return None
    if math.isnan(value) or math.isinf(value):
        return None
    return value


def parse_matrix(text, name="uploaded.csv"):
    if not isinstance(text, str) or not text.strip():
        raise ValueError("表达矩阵为空，请上传 CSV / TSV 文件或粘贴文本")

    text = text.lstrip("\ufeff")
    lines = [line for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n") if line.strip()]
    if len(lines) < 3:
        raise ValueError("至少需要 1 行表头与 2 行基因数据")

    delimiter = _detect_delimiter(lines[0])
    rows = list(csv.reader(lines, delimiter=delimiter))
    header = [cell.strip() for cell in rows[0]]

    if len(header) < 3:
        raise ValueError("至少需要 1 个基因列与 2 个样本列")
    if len(header) - 1 > MAX_SAMPLES:
        raise ValueError(f"样本数超过上限（{MAX_SAMPLES}）")

    samples = header[1:]
    if any(not sample for sample in samples):
        raise ValueError("表头中存在空的样本名，请检查文件格式")

    genes = []
    values = []
    warnings = []
    seen = {}
    skipped_rows = 0
    duplicate_ids = 0
    invalid_cells = 0

    for row in rows[1:]:
        if not row or not row[0].strip():
            skipped_rows += 1
            continue
        gene_id = row[0].strip()
        raw_cells = row[1 : len(header)]
        parsed = [_to_float(cell) for cell in raw_cells]
        if len(parsed) < len(samples):
            parsed += [None] * (len(samples) - len(parsed))

        bad = sum(1 for value in parsed if value is None)
        invalid_cells += bad

        if all(value is None for value in parsed):
            skipped_rows += 1
            warnings.append(f"基因 {gene_id} 没有任何有效数值，已跳过")
            continue

        if gene_id in seen:
            duplicate_ids += 1
            seen[gene_id] += 1
            gene_id = f"{gene_id}_{seen[gene_id]}"
            warnings.append(f"基因 ID 重复，已重命名为 {gene_id}")
        else:
            seen[gene_id] = 1

        if bad:
            warnings.append(f"{gene_id}: {bad} 个缺失 / 非数值单元格已用该基因均值填补")

        genes.append(gene_id)
        values.append(parsed)

        if len(genes) > MAX_GENES:
            raise ValueError(f"基因数超过上限（{MAX_GENES}），请先过滤低表达基因")

    if len(genes) < 2:
        raise ValueError("有效基因少于 2 行，无法进行差异分析")

    missing_cells = 0
    for row in values:
        good = [value for value in row if value is not None]
        fill = sum(good) / len(good)
        for index, value in enumerate(row):
            if value is None:
                row[index] = fill
                missing_cells += 1

    flat = [value for row in values for value in row]
    minimum, maximum = min(flat), max(flat)
    average = sum(flat) / len(flat)

    integers = all(abs(value - round(value)) < 1e-9 for value in flat)
    scale = "raw" if integers and maximum > 40 else "log2"
    transformed = False
    if scale == "raw":
        values = [[math.log2(value + 1.0) for value in row] for row in values]
        flat = [value for row in values for value in row]
        minimum, maximum = min(flat), max(flat)
        average = sum(flat) / len(flat)
        transformed = True
        warnings.append("检测到原始计数矩阵，分析前已自动执行 log2(x + 1) 转换")

    zero_var = sum(1 for row in values if max(row) - min(row) < 1e-9)
    if zero_var:
        warnings.append(f"{zero_var} 个基因在所有样本中表达恒定，差异检验结果可能不稳定")

    groups = infer_groups(samples)
    if len(groups) < 2:
        warnings.append("未能从样本名推断出两组，请在样本名中使用 Control_1 / Treatment_1 这类前缀")

    report = {
        "gene_count": len(genes),
        "sample_count": len(samples),
        "missing_cells": missing_cells,
        "invalid_cells": invalid_cells,
        "skipped_rows": skipped_rows,
        "duplicate_ids": duplicate_ids,
        "zero_variance_genes": zero_var,
        "scale": scale,
        "transformed": transformed,
        "min": round(minimum, 3),
        "max": round(maximum, 3),
        "mean": round(average, 3),
        "delimiter": "TSV" if delimiter == "\t" else "CSV",
        "warnings": warnings[:8],
        "warning_count": len(warnings),
    }

    return {
        "name": name,
        "genes": genes,
        "samples": samples,
        "values": [[round(value, 4) for value in row] for row in values],
        "groups": groups,
        "scale": scale,
        "storage_scale": "log2",
        "report": report,
    }


def validate_dataset(payload):
    """校验来自前端的结构化数据集，返回规范化后的副本。"""
    if not isinstance(payload, dict):
        raise ValueError("缺少表达矩阵数据")

    genes = payload.get("genes")
    samples = payload.get("samples")
    values = payload.get("values")

    if not isinstance(genes, list) or len(genes) < 2:
        raise ValueError("数据集中基因数量不足")
    if not isinstance(samples, list) or len(samples) < 2:
        raise ValueError("数据集中样本数量不足")
    if not isinstance(values, list) or len(values) != len(genes):
        raise ValueError("表达矩阵维度与基因列表不一致")
    if len(genes) > MAX_GENES or len(samples) > MAX_SAMPLES:
        raise ValueError("数据集超出分析上限")

    clean = []
    for row in values:
        if not isinstance(row, list) or len(row) != len(samples):
            raise ValueError("表达矩阵存在维度不一致的行")
        parsed = [_to_float(cell) for cell in row]
        if any(cell is None for cell in parsed):
            raise ValueError("表达矩阵中存在缺失或非数值单元格")
        clean.append([float(cell) for cell in parsed])

    groups = payload.get("groups")
    if not isinstance(groups, list) or not groups:
        groups = infer_groups(samples)

    known = set(samples)
    normalized_groups = []
    for group in groups:
        if not isinstance(group, dict):
            continue
        members = [sample for sample in group.get("samples", []) if sample in known]
        if members:
            normalized_groups.append({"name": str(group.get("name") or "Group"), "samples": members})
    if not normalized_groups:
        normalized_groups = infer_groups(samples)

    return {
        "name": payload.get("name") or "dataset",
        "genes": [str(gene) for gene in genes],
        "samples": [str(sample) for sample in samples],
        "values": clean,
        "groups": normalized_groups,
        "scale": payload.get("scale") or "log2",
        "storage_scale": "log2",
        "report": payload.get("report") or {},
    }
