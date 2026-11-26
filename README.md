# ATLAS · 转录组差异表达与功能富集分析平台

面向生物信息学课程期末项目的转录组分析平台：Vue 3 + Flask，**全部计算在本地完成**，不依赖外部数据库或网络接口。

界面以暗色科研仪表盘为基调（紫色主调 + 青绿数据色）。火山图、PCA、相关性热图、表达热图、富集条形图 / 气泡图全部为手写 SVG，不引入图表库。

## 功能模块

| 模块 | 说明 |
| --- | --- |
| 数据工作台 | CSV / TSV 表达矩阵上传与粘贴、缺失值填补、重复 ID 处理、分组自动推断、矩阵预览、数据集质量报告 |
| 差异表达 | log2 fold change + Welch t 检验 + Benjamini-Hochberg 校正，可按 `|log2FC|` 与 q 值筛选，火山图交互查看基因，列表支持搜索 / 过滤 / 导出 CSV |
| 表达模式 | 样本 PCA（Jacobi 特征分解）、样本 Pearson 相关性热图、Top 40 差异基因 z-score 热图、代表性基因表达轮廓 |
| 功能富集 | 内置 GO / KEGG 离线注释库，超几何检验 + BH 校正，富集条形图、气泡图与可展开的条目基因列表 |
| 方法说明 | 完整公式、阈值约定、数据格式与接口一览 |

首页点击「载入示例矩阵」即可用内置的 **240 基因 × 12 样本** 数据跑通全流程（含 85 个植入的差异基因），无需准备任何文件。

## 目录结构

```
.
├── backend/
│   ├── app.py                 # Flask 路由
│   ├── requirements.txt
│   └── bio/
│       ├── matrix.py          # 表达矩阵解析、分组推断与质量报告
│       ├── stats.py           # Welch t / BH / Pearson / PCA / 超几何（纯 Python）
│       ├── diffexp.py         # 差异表达分析
│       ├── patterns.py        # PCA、相关性、热图、表达轮廓
│       ├── annotations.py     # 内置 GO / KEGG 注释库与富集分析
│       └── demo.py            # 内置示例表达矩阵
└── frontend/
    ├── src/
    │   ├── views/             # 5 个页面
    │   ├── components/        # 手写 SVG 图表与通用组件
    │   ├── styles/base.css    # 设计系统
    │   ├── api.js             # 接口封装
    │   └── store.js           # 全局状态与分析流程
    └── vite.config.js
```

## 本地运行

需要 Python 3.10+ 与 Node.js 18+。

### 1. 启动后端

```bash
cd backend
pip install -r requirements.txt
python -m flask --app app run --port 5000 --no-reload
```

后端运行在 `http://127.0.0.1:5000`。

### 2. 启动前端

```bash
cd frontend
npm install
npm run dev
```

打开 `http://127.0.0.1:5173`，Vite 已将 `/api` 代理到后端。

### 3. 单端口部署（可选）

```bash
cd frontend
npm run build
cd ../backend
python -m flask --app app run --port 5000
```

Flask 会自动托管 `frontend/dist`，直接访问 `http://127.0.0.1:5000` 即可。

## 数据格式

第一行为表头（第一个单元格为基因列名），第一列为基因 ID，其余每列为样本：

```csv
gene,Control_1,Control_2,Control_3,Treatment_1,Treatment_2,Treatment_3
CCNB1,8.21,8.04,8.35,10.52,10.88,10.41
SDHA,9.84,9.62,9.71,7.41,7.66,7.52
```

- 样本名建议使用 `Control_1` / `Treatment_1` 这类前缀，系统会按首个分隔符前的字符串自动分组。
- 非数值 / 缺失单元格会用该基因的有效均值填补。
- 检测到原始计数矩阵（整数且最大値 > 40）时，自动执行 `log2(x + 1)` 转换并给出提示。

## 接口一览

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/health` | 健康检查 |
| GET | `/api/demo` | 内置 240 × 12 示例表达矩阵 |
| POST | `/api/dataset` | 解析并校验 CSV / TSV 文本 |
| POST | `/api/diffexp` | log2FC + Welch t + BH 差异分析 |
| POST | `/api/patterns` | 样本 PCA、相关性、表达热图 |
| POST | `/api/enrich` | GO / KEGG 超几何富集 |

请求统一返回 `{ "ok": true, "data": ... }` 或 `{ "ok": false, "error": "..." }`。

## 算法说明

- **预处理**：逐单元格校验，缺失值按基因均值填补，重复基因 ID 追加序号；整数计数矩阵自动做 `log2(x + 1)` 变换。
- **差异表达**：`log2FC = mean(treatment) − mean(control)`；Welch t 检验（不假设方差齐性）计算双侧 p 值，不完全 Beta 函数由纯 Python 连分式实现；随后用 Benjamini-Hochberg 校正得到 q 值。
- **筛选**：默认 `q ≤ 0.05` 且 `|log2FC| ≥ 1` 判定为差异基因，阈值可在页面调整。
- **PCA**：取方差最大的 500 个基因，按基因中心化后构造样本协方差矩阵，用 Jacobi 迭代做特征分解，取前两个主成分并输出解释方差比例。
- **热图**：每个基因跨样本做 z-score 标准化，颜色截断在 ±2.5。
- **富集**：以内置注释库与全部背景基因做超几何检验，`P(X ≥ k)` 使用对数 Gamma 函数稳定计算，再对条目做 BH 校正；Fold enrichment = `(k/n) / (K/N)`。

## 已知限制

- 注释库为内置离线教学数据（真实的 GO / KEGG 条目名称 + 常用基因符号）；上传数据中未收录的基因会获得确定性兜底注释，因此上传数据的富集结果仅用于流程演示。
- 不进行批次校正，也不对计数数据拟合负二项模型；样本量较小时结论仅供课堂练习。
- 为控制纯 Python 的计算量，PCA 最多使用 60 个样本与 500 个高变基因，表达矩阵上限为 4000 个基因 × 200 个样本。
