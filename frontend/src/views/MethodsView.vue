<script setup>
import Panel from '../components/Panel.vue'
import AppIcon from '../components/AppIcon.vue'
</script>

<template>
  <div class="view">
    <div class="page-head">
      <div>
        <h2>Methods &amp; Notes <span class="zh">方法说明</span></h2>
        <p>本项目刻意选择课程层面可解释、可手算验证的统计方法，不使用 DESeq2 / limma 等需要复杂模型拟合的流程。所有计算均由纯 Python 与手写 SVG 完成。</p>
      </div>
      <div class="tag-row">
        <span class="badge badge-violet">Vue 3</span>
        <span class="badge badge-teal">Flask</span>
        <span class="badge badge-dim">无 numpy / scipy</span>
      </div>
    </div>

    <Panel en="Workflow" zh="分析流程">
      <div class="flow-diagram">
        <div class="flow-node">
          <span class="k">STEP 01</span>
          <span class="t">表达矩阵</span>
          <span class="d">CSV / TSV<br />基因 × 样本</span>
        </div>
        <span class="flow-arrow"><AppIcon name="arrow" /></span>
        <div class="flow-node">
          <span class="k">STEP 02</span>
          <span class="t">检查与预处理</span>
          <span class="d">缺失填补 · 去重<br />log2(x+1)</span>
        </div>
        <span class="flow-arrow"><AppIcon name="arrow" /></span>
        <div class="flow-node">
          <span class="k">STEP 03</span>
          <span class="t">差异检验</span>
          <span class="d">log2FC<br />Welch t · BH</span>
        </div>
        <span class="flow-arrow"><AppIcon name="arrow" /></span>
        <div class="flow-node">
          <span class="k">STEP 04</span>
          <span class="t">表达模式</span>
          <span class="d">PCA · Pearson<br />z-score 热图</span>
        </div>
        <span class="flow-arrow"><AppIcon name="arrow" /></span>
        <div class="flow-node">
          <span class="k">STEP 05</span>
          <span class="t">功能富集</span>
          <span class="d">GO / KEGG<br />超几何检验</span>
        </div>
      </div>
    </Panel>

    <div class="method-grid">
      <div class="method-card">
        <h4><AppIcon name="grid" />数据预处理</h4>
        <p>解析 CSV / TSV 后逐单元格校验；非数值或空单元格用该基因的有效均值填补；重复基因 ID 自动追加序号；样本名按首个分隔符前缀推断分组。</p>
        <p>若检测到整数计数矩阵（最大値 > 40），自动执行 log2(x + 1) 变换，使后续 t 检验建立在近似正态的对数尺度上。</p>
        <pre class="formula">x' = log2(x + 1)
group("Control_3") = "Control"</pre>
      </div>

      <div class="method-card">
        <h4><AppIcon name="activity" />差异表达</h4>
        <p>以处理组均值减对照组均值得到 log2 fold change。Welch t 检验不要求两组方差相等，自由度按 Welch–Satterthwaite 公式近似。</p>
        <pre class="formula">log2FC = mean(treat) − mean(ctrl)

t = (m₂ − m₁) / √(s₁²/n₁ + s₂²/n₂)

p = 2 · P(T_df ≥ |t|)</pre>
        <p>对所有基因的 p 值执行 Benjamini-Hochberg 校正得到 q 值，默认以 q ≤ 0.05 且 |log2FC| ≥ 1 判定差异基因。</p>
        <pre class="formula">q₍ᵢ₎ = minₖ≥ᵢ { p₍ₖ₎ · m / k }</pre>
      </div>

      <div class="method-card">
        <h4><AppIcon name="scatter" />表达模式</h4>
        <p>热图对每个基因跨样本做 z-score 标准化，使不同表达丰度的基因可以在同一色阶下比较；颜色范围截断在 ±2.5。</p>
        <pre class="formula">z = (x − mean_gene) / sd_gene  ∈ [−2.5, 2.5]</pre>
        <p>PCA 取方差最大的 500 个基因，按基因中心化后构造样本协方差矩阵，再用 Jacobi 迭代做特征分解，取前两个主成分。</p>
        <pre class="formula">r = Σ(xᵢ − x̄)(yᵢ − ȳ)
    / √(Σ(xᵢ − x̄)² · Σ(yᵢ − ȳ)²)</pre>
      </div>

      <div class="method-card">
        <h4><AppIcon name="pathway" />功能富集</h4>
        <p>背景为表达矩阵中的全部基因。对每个注释条目统计命中数 k，使用超几何分布计算“至少命中 k 个”的概率，再做 BH 校正。</p>
        <pre class="formula">P(X ≥ k) = Σ  C(K, x)·C(N−K, n−x) / C(N, n)

N = 背景基因数    K = 条目内基因数
n = 查询基因数    k = 查询命中数</pre>
        <p>Fold enrichment = (k / n) / (K / N)，用于衡量条目相对背景的富集倍数。</p>
      </div>

      <div class="method-card">
        <h4><AppIcon name="filter" />筛选阈值</h4>
        <p>默认 |log2FC| ≥ 1（处理组约为对照组的 2 倍或 0.5 倍）与 q ≤ 0.05；富集结果以 q ≤ 0.2 作为“显著条目”的宽松提示，方便课堂展示。</p>
        <p>阈值可以在差异表达页面自由调整，但每次修改后都需要重新运行分析，结果不会自动刷新。</p>
        <pre class="formula">up:   q ≤ 0.05 且 log2FC ≥ +1
down: q ≤ 0.05 且 log2FC ≤ −1</pre>
      </div>

      <div class="method-card">
        <h4><AppIcon name="info" />注释库</h4>
        <p>GO / KEGG 注释库内置在 <span class="mono">backend/bio/annotations.py</span> 中，包含 10 个功能主题与 240 个常用基因符号，条目使用真实的 GO ID 与 KEGG 通路 ID。</p>
        <p>上传数据中未收录的基因会获得确定性的兜底注释，保证富集流程可以跑通；因此上传数据的富集结果仅用于流程演示。</p>
      </div>
    </div>

    <Panel en="Input Contract" zh="数据格式">
      <div class="contract">
        <pre class="code-block">gene,Control_1,Control_2,Control_3,Treatment_1,Treatment_2,Treatment_3
CCNB1,8.21,8.04,8.35,10.52,10.88,10.41
SDHA,9.84,9.62,9.71,7.41,7.66,7.52
...</pre>
        <div class="contract-notes">
          <div class="note info">
            <AppIcon name="check" />
            <span>第一列为基因 ID，首行为样本名；样本名建议使用 <span class="mono">Control_1</span> / <span class="mono">Treatment_1</span> 这类前缀，便于自动分组。</span>
          </div>
          <div class="note">
            <AppIcon name="alert" />
            <span>本平台面向教学演示：不进行批次校正、不建模离散计数分布，也不做多重检验以外的模型诊断；样本量过小时结论仅供流程练习。</span>
          </div>
        </div>
      </div>
    </Panel>

    <Panel en="API Endpoints" zh="接口一览">
      <table class="data-table">
        <thead>
          <tr>
            <th>方法</th>
            <th>路径</th>
            <th>说明</th>
          </tr>
        </thead>
        <tbody>
          <tr><td>GET</td><td class="gene-name">/api/demo</td><td class="wrap">内置 240 × 12 示例表达矩阵</td></tr>
          <tr><td>POST</td><td class="gene-name">/api/dataset</td><td class="wrap">解析并校验 CSV / TSV 文本</td></tr>
          <tr><td>POST</td><td class="gene-name">/api/diffexp</td><td class="wrap">log2FC + Welch t + BH 差异分析</td></tr>
          <tr><td>POST</td><td class="gene-name">/api/patterns</td><td class="wrap">样本 PCA、相关性、表达热图</td></tr>
          <tr><td>POST</td><td class="gene-name">/api/enrich</td><td class="wrap">GO / KEGG 超几何富集</td></tr>
        </tbody>
      </table>
    </Panel>

    <div class="footnote mono">
      BUILT FOR A BIOINFORMATICS COURSE PROJECT · NO NETWORK · NO EXTERNAL DATABASE
    </div>
  </div>
</template>

<style scoped>
.contract {
  display: grid;
  grid-template-columns: minmax(0, 1.1fr) minmax(0, 0.9fr);
  gap: 16px;
  align-items: start;
}

.contract-notes {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.footnote {
  text-align: center;
  font-size: 9px;
  letter-spacing: 0.22em;
  color: #4c5568;
  padding: 4px 0 10px;
}

@media (max-width: 960px) {
  .contract {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
