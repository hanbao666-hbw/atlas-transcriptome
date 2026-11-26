"""ATLAS · 转录组差异表达与功能富集分析平台 · Flask 后端。

所有解析、统计与富集计算均在本地完成，不访问外部数据库或网络接口。
"""

import os

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

from bio import annotations, diffexp, matrix, patterns
from bio.demo import build_demo

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024
CORS(app)

DIST_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend", "dist"))


# ---------------------------------------------------------------- 工具函数
def _ok(data):
    return jsonify({"ok": True, "data": data})


def _fail(message, status=400):
    return jsonify({"ok": False, "error": message}), status


def _payload():
    return request.get_json(silent=True) or {}


def _number(value, default, minimum=None, maximum=None):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    if minimum is not None:
        number = max(minimum, number)
    if maximum is not None:
        number = min(maximum, number)
    return number


def _dataset(payload):
    return matrix.validate_dataset(payload.get("dataset"))


# ---------------------------------------------------------------- 接口
@app.get("/api/health")
def health():
    return _ok({"status": "ok", "service": "transcriptome-atlas"})


@app.get("/api/demo")
def demo():
    return _ok(build_demo())


@app.post("/api/dataset")
def dataset():
    payload = _payload()
    text = payload.get("text") or ""
    name = (payload.get("name") or "uploaded.csv").strip()
    try:
        parsed = matrix.parse_matrix(text, name=name)
    except ValueError as exc:
        return _fail(str(exc))
    return _ok(parsed)


@app.post("/api/diffexp")
def diffexp_analysis():
    payload = _payload()
    try:
        data = _dataset(payload)
        control = payload.get("control")
        treatment = payload.get("treatment")
        group_names = [group["name"] for group in data["groups"]]
        if not control or not treatment:
            if len(group_names) < 2:
                return _fail("数据集中至少需要两个分组，请检查样本命名")
            control, treatment = group_names[0], group_names[1]

        result = diffexp.differential_expression(
            data,
            control=control,
            treatment=treatment,
            log2fc=_number(payload.get("log2fc"), 1.0, 0.0, 10.0),
            q_threshold=_number(payload.get("qvalue"), 0.05, 0.0, 1.0),
        )
    except ValueError as exc:
        return _fail(str(exc))
    return _ok(result)


@app.post("/api/patterns")
def expression_patterns():
    payload = _payload()
    try:
        data = _dataset(payload)
        genes = payload.get("genes")
        if genes is not None and not isinstance(genes, list):
            genes = None
        result = patterns.sample_patterns(data, genes=genes)
    except ValueError as exc:
        return _fail(str(exc))
    return _ok(result)


@app.post("/api/enrich")
def enrichment():
    payload = _payload()
    try:
        data = _dataset(payload)
        genes = payload.get("genes")
        if not isinstance(genes, list) or not genes:
            return _fail("请先选择一组差异基因")
        result = annotations.enrichment(
            genes,
            background=data["genes"],
            database=payload.get("database") or "GO",
        )
    except ValueError as exc:
        return _fail(str(exc))
    return _ok(result)


# ---------------------------------------------------------------- 生产模式：托管前端构建产物
if os.path.isdir(DIST_DIR):

    @app.get("/")
    @app.get("/<path:path>")
    def serve_frontend(path="index.html"):
        if path.startswith("api/"):
            return _fail("接口不存在", 404)
        target = os.path.join(DIST_DIR, path)
        if os.path.isfile(target):
            return send_from_directory(DIST_DIR, path)
        return send_from_directory(DIST_DIR, "index.html")


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"Transcriptome Atlas API -> http://127.0.0.1:{port}")
    app.run(host="127.0.0.1", port=port, debug=True)
