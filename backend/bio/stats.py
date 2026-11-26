"""纯 Python 统计工具。

实现课程可解释的统计方法：描述统计、Welch t 检验、Benjamini-Hochberg 校正、
Pearson 相关、Jacobi 特征分解（PCA）与超几何检验。全部代码在本地运行，
不依赖 numpy / scipy。
"""

import math

TINY = 1e-30


# ---------------------------------------------------------------- 描述统计
def mean(values):
    return sum(values) / len(values) if values else 0.0


def variance(values):
    n = len(values)
    if n < 2:
        return 0.0
    m = mean(values)
    return sum((v - m) ** 2 for v in values) / (n - 1)


def sd(values):
    return math.sqrt(variance(values))


def safe_log10(value):
    if value is None or value <= 0:
        return 0.0
    return math.log10(value)


# ---------------------------------------------------------------- 不完全 Beta
def _betacf(a, b, x):
    """不完全 Beta 函数的连分式展开（Lentz 算法）。"""
    qab = a + b
    qap = a + 1.0
    qam = a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < TINY:
        d = TINY
    d = 1.0 / d
    h = d
    for m in range(1, 240):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < TINY:
            d = TINY
        c = 1.0 + aa / c
        if abs(c) < TINY:
            c = TINY
        d = 1.0 / d
        h *= d * c

        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < TINY:
            d = TINY
        c = 1.0 + aa / c
        if abs(c) < TINY:
            c = TINY
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-12:
            break
    return h


def _betai(a, b, x):
    """正则化不完全 Beta 函数 I_x(a, b)。"""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    lbeta = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
    front = math.exp(lbeta + a * math.log(x) + b * math.log(1.0 - x))
    if x < (a + 1.0) / (a + b + 2.0):
        return front * _betacf(a, b, x) / a
    return 1.0 - front * _betacf(b, a, 1.0 - x) / b


def t_two_sided_p(t, df):
    """t 分布双侧 p 值：P(|T| >= |t|)。"""
    if df <= 0:
        return 1.0
    x = df / (df + t * t)
    return _betai(df / 2.0, 0.5, x)


# ---------------------------------------------------------------- 检验
def welch_ttest(control, treatment):
    """Welch 两样本 t 检验（不假设方差齐性）。

    返回 t、df 与双侧 p；t 为正表示 treatment > control。
    """
    n1, n2 = len(control), len(treatment)
    if n1 < 2 or n2 < 2:
        return {"t": 0.0, "df": 0.0, "p": 1.0}

    m1, m2 = mean(control), mean(treatment)
    v1, v2 = variance(control), variance(treatment)
    se = math.sqrt(v1 / n1 + v2 / n2)

    if se <= 0.0:
        if abs(m2 - m1) < 1e-12:
            return {"t": 0.0, "df": n1 + n2 - 2, "p": 1.0}
        return {"t": math.copysign(60.0, m2 - m1), "df": n1 + n2 - 2, "p": 0.0}

    t = (m2 - m1) / se
    denom = (v1 / n1) ** 2 / (n1 - 1) + (v2 / n2) ** 2 / (n2 - 1)
    df = (v1 / n1 + v2 / n2) ** 2 / denom if denom > 0 else n1 + n2 - 2
    return {"t": t, "df": df, "p": t_two_sided_p(t, df)}


def bh_adjust(pvalues):
    """Benjamini-Hochberg FDR 校正，返回与输入同序的 q 值。"""
    n = len(pvalues)
    if not n:
        return []
    order = sorted(range(n), key=lambda i: pvalues[i])
    qvalues = [0.0] * n
    running = 1.0
    for rank in range(n - 1, -1, -1):
        idx = order[rank]
        running = min(running, pvalues[idx] * n / (rank + 1))
        qvalues[idx] = min(1.0, running)
    return qvalues


def pearson(x, y):
    n = len(x)
    if n < 2 or len(y) != n:
        return 0.0
    mx, my = mean(x), mean(y)
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y))
    sxx = sum((a - mx) ** 2 for a in x)
    syy = sum((b - my) ** 2 for b in y)
    if sxx <= 0 or syy <= 0:
        return 0.0
    return sxy / math.sqrt(sxx * syy)


# ---------------------------------------------------------------- PCA
def jacobi_eigen(matrix, max_iter=120):
    """对称矩阵的 Jacobi 特征分解。

    返回 (特征值降序, 特征向量矩阵)，特征向量按列存放：vectors[row][component]。
    """
    n = len(matrix)
    a = [row[:] for row in matrix]
    v = [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]

    for _ in range(max_iter):
        off = math.sqrt(sum(a[i][j] ** 2 for i in range(n) for j in range(i + 1, n)))
        if off < 1e-10:
            break
        for p in range(n - 1):
            for q in range(p + 1, n):
                if abs(a[p][q]) < 1e-14:
                    continue
                theta = (a[q][q] - a[p][p]) / (2.0 * a[p][q])
                sign = 1.0 if theta >= 0 else -1.0
                t = sign / (abs(theta) + math.sqrt(theta * theta + 1.0))
                c = 1.0 / math.sqrt(t * t + 1.0)
                s = t * c
                for k in range(n):
                    akp, akq = a[k][p], a[k][q]
                    a[k][p] = c * akp - s * akq
                    a[k][q] = s * akp + c * akq
                for k in range(n):
                    apk, aqk = a[p][k], a[q][k]
                    a[p][k] = c * apk - s * aqk
                    a[q][k] = s * apk + c * aqk
                for k in range(n):
                    vkp, vkq = v[k][p], v[k][q]
                    v[k][p] = c * vkp - s * vkq
                    v[k][q] = s * vkp + c * vkq

    pairs = sorted(
        ((a[i][i], [v[k][i] for k in range(n)]) for i in range(n)),
        key=lambda item: -item[0],
    )
    values = [pair[0] for pair in pairs]
    vectors = [[pair[1][row] for pair in pairs] for row in range(n)]
    return values, vectors


def pca_scores(matrix, components=2):
    """对样本 × 基因矩阵做 PCA（样本为观测）。

    矩阵会在内部按基因中心化，返回样本得分与各主成分解释方差比例。
    """
    n = len(matrix)
    if n < 2 or not matrix[0]:
        return {"scores": [[0.0, 0.0] for _ in range(n)], "explained": [0.0, 0.0]}

    p = len(matrix[0])
    col_means = [mean([matrix[i][j] for i in range(n)]) for j in range(p)]
    centered = [[matrix[i][j] - col_means[j] for j in range(p)] for i in range(n)]

    cov = [
        [sum(centered[i][k] * centered[j][k] for k in range(p)) / (n - 1) for j in range(n)]
        for i in range(n)
    ]
    values, vectors = jacobi_eigen(cov)
    total = sum(max(v, 0.0) for v in values) or 1.0
    explained = [max(v, 0.0) / total for v in values]

    k = min(components, n)
    scores = []
    for row in range(n):
        scores.append(
            [
                vectors[row][comp] * math.sqrt(max(values[comp], 0.0))
                for comp in range(k)
            ]
        )

    # 固定主成分方向，保证同一数据集每次结果一致
    for comp in range(k):
        anchor = max(range(n), key=lambda r: abs(scores[r][comp]))
        if scores[anchor][comp] < 0:
            for row in range(n):
                scores[row][comp] = -scores[row][comp]

    while len(explained) < components:
        explained.append(0.0)
    return {"scores": scores, "explained": explained[:components]}


# ---------------------------------------------------------------- 超几何检验
def _log_comb(n, k):
    if k < 0 or k > n:
        return float("-inf")
    return math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)


def hypergeom_sf(k, population, successes, draws):
    """P(X >= k)，X ~ Hypergeometric(population, successes, draws)。"""
    if k <= 0:
        return 1.0
    upper = min(successes, draws)
    if k > upper:
        return 0.0
    denominator = _log_comb(population, draws)
    total = 0.0
    for x in range(k, upper + 1):
        term = _log_comb(successes, x) + _log_comb(population - successes, draws - x)
        total += math.exp(term - denominator)
    return min(1.0, total)
