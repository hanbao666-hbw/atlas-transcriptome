<script setup>
import { computed, ref } from 'vue'
import Panel from '../components/Panel.vue'
import AppIcon from '../components/AppIcon.vue'
import MatrixMark from '../components/MatrixMark.vue'
import { state, loadDemo, loadMatrix, runDiff, setView, notify } from '../store'
import { fmtNumber, fmtPct, groupColor, heatColor } from '../utils'

const text = ref('')
const dragging = ref(false)
const fileInput = ref(null)

const dataset = computed(() => state.dataset)
const groups = computed(() => dataset.value?.groups || [])
const groupNames = computed(() => groups.value.map((group) => group.name))
const report = computed(() => dataset.value?.report || {})

const validRatio = computed(() => {
  const info = report.value
  if (!info.gene_count || !info.sample_count) return '—'
  const total = info.gene_count * info.sample_count
  const bad = (info.missing_cells || 0) + (info.invalid_cells || 0)
  return fmtPct(((total - bad) / total) * 100, 2)
})

const textStats = computed(() => {
  const lines = text.value ? text.value.split(/\r?\n/).filter((line) => line.trim()).length : 0
  return { lines, chars: text.value.length }
})

const previewRows = computed(() => {
  if (!dataset.value) return []
  return dataset.value.values.slice(0, 10).map((row, index) => ({
    gene: dataset.value.genes[index],
    cells: row.map((value) => ({ value: value.toFixed(2), background: cellBackground(value, row) })),
  }))
})

function cellBackground(value, row) {
  const mean = row.reduce((sum, item) => sum + item, 0) / row.length
  const variance = row.reduce((sum, item) => sum + (item - mean) ** 2, 0) / Math.max(1, row.length - 1)
  const sd = Math.sqrt(variance)
  const z = sd > 1e-9 ? (value - mean) / sd : 0
  const rgb = heatColor(z).match(/\d+/g) || [20, 27, 41]
  return `rgba(${rgb[0]}, ${rgb[1]}, ${rgb[2]}, 0.55)`
}

function pickFile() {
  fileInput.value?.click()
}

async function readFile(file) {
  if (!file) return
  try {
    const content = await file.text()
    text.value = content
    await loadMatrix(content, file.name)
  } catch {
    notify('文件读取失败，请确认为纯文本 CSV / TSV')
  }
}

async function onFile(event) {
  const file = event.target.files?.[0]
  await readFile(file)
  event.target.value = ''
}

async function onDrop(event) {
  dragging.value = false
  await readFile(event.dataTransfer?.files?.[0])
}

async function submitText() {
  if (!text.value.trim()) {
    notify('请先粘贴表达矩阵文本，或直接上传文件')
    return
  }
  await loadMatrix(text.value, 'pasted-matrix.csv')
}

function clearText() {
  text.value = ''
}

async function startAnalysis() {
  const ok = await runDiff()
  if (ok) setView('diff')
}

const pipeline = computed(() => [
  {
    key: 'workspace',
    index: '01',
    name: 'Load & QC',
    zh: '载入与检查',
    icon: 'grid',
    desc: '解析矩阵、填补缺失、推断分组',
    done: !!dataset.value,
  },
  {
    key: 'diff',
    index: '02',
    name: 'Differential',
    zh: '差异表达',
    icon: 'activity',
    desc: 'log2FC · Welch t · BH 校正',
    done: !!state.diff,
  },
  {
    key: 'patterns',
    index: '03',
    name: 'Patterns',
    zh: '表达模式',
    icon: 'scatter',
    desc: 'PCA · 相关性 · 热图',
    done: !!state.patterns,
  },
  {
    key: 'enrich',
    index: '04',
    name: 'Enrichment',
    zh: '功能富集',
    icon: 'pathway',
    desc: 'GO / KEGG · 超几何检验',
    done: !!state.enrich,
  },
])
</script>

<template>
  <div class="view">
    <section class="hero">
      <div class="hero-copy">
        <div class="hero-eyebrow">
          <span class="dot"></span>
          RNA-SEQ · DIFFERENTIAL EXPRESSION · ENRICHMENT
        </div>
        <h1>
          Expression<br />
          <span class="accent">Atlas</span>
        </h1>
        <p>
          上传表达矩阵，在本地完成从数据检查、差异检验到 GO / KEGG 功能富集的完整链路。
          无需联网、无需登录，也不上传任何样本数据。
        </p>
        <div class="hero-actions">
          <button type="button" class="btn btn-primary" :disabled="state.busy === 'dataset'" @click="loadDemo">
            <span v-if="state.busy === 'dataset'" class="spinner"></span>
            <AppIcon v-else name="play" />
            载入示例矩阵
          </button>
          <button type="button" class="btn" @click="pickFile">
            <AppIcon name="upload" />
            上传 CSV / TSV
          </button>
          <button type="button" class="btn btn-ghost" @click="setView('methods')">
            <AppIcon name="book" />
            分析流程
          </button>
        </div>
        <div class="hero-chips">
          <span class="chip"><span class="dot"></span>240 × 12 内置示例</span>
          <span class="chip">Welch t + BH</span>
          <span class="chip">GO / KEGG 离线注释</span>
        </div>
      </div>

      <div class="hero-visual">
        <div class="hero-halo"></div>
        <div class="hero-frame">
          <MatrixMark />
        </div>
        <div class="float-badge genes"><b>{{ dataset ? dataset.genes.length : 240 }}</b><span>GENES</span></div>
        <div class="float-badge samples"><b>{{ dataset ? dataset.samples.length : 12 }}</b><span>SAMPLES</span></div>
      </div>

      <input ref="fileInput" type="file" accept=".csv,.tsv,.txt" hidden @change="onFile" />
    </section>

    <div v-if="dataset" class="stat-grid">
      <div class="stat">
        <div class="label">Genes</div>
        <div class="value">{{ fmtNumber(dataset.genes.length) }}<small>个</small></div>
        <div class="foot">参与检验的基因数</div>
      </div>
      <div class="stat accent-teal">
        <div class="label">Samples</div>
        <div class="value">{{ dataset.samples.length }}<small>例</small></div>
        <div class="foot">{{ groups.length }} 个分组</div>
      </div>
      <div class="stat accent-blue">
        <div class="label">Comparisons</div>
        <div class="value">{{ state.params.control || '—' }}<small>vs</small></div>
        <div class="foot">{{ state.params.treatment || '待选择处理组' }}</div>
      </div>
      <div class="stat accent-amber">
        <div class="label">Data Integrity</div>
        <div class="value">{{ validRatio }}</div>
        <div class="foot">有效数值占比 · {{ report.delimiter || 'CSV' }}</div>
      </div>
    </div>

    <div class="grid-2">
      <Panel en="Expression Matrix" zh="表达矩阵输入">
        <template #actions>
          <button type="button" class="btn btn-sm" @click="pickFile">
            <AppIcon name="file" />
            选择文件
          </button>
        </template>

        <div
          class="dropzone"
          :class="{ drag: dragging }"
          role="button"
          tabindex="0"
          @click="pickFile"
          @keydown.enter="pickFile"
          @dragover.prevent="dragging = true"
          @dragleave.prevent="dragging = false"
          @drop.prevent="onDrop"
        >
          <span class="dropzone-icon"><AppIcon name="upload" /></span>
          <span class="dropzone-text">
            <span class="dropzone-title">拖入 CSV / TSV 文件</span>
            <span class="dropzone-sub">第一列为基因 ID，首行为样本名 · 单文件 ≤ 8 MB</span>
          </span>
          <span class="dropzone-cta btn btn-sm">浏览文件</span>
        </div>

        <div class="divider-label">or paste matrix</div>

        <textarea
          v-model="text"
          class="input matrix-textarea"
          spellcheck="false"
          placeholder="gene,Control_1,Control_2,Treatment_1,Treatment_2&#10;CCNB1,8.21,8.04,10.52,10.88&#10;SDHA,9.84,9.62,7.41,7.66&#10;..."
        ></textarea>

        <div class="input-foot">
          <div class="input-meta mono">
            {{ textStats.lines }} 行
            <span class="sep">·</span>
            {{ fmtNumber(textStats.chars) }} 字符
          </div>
          <div class="input-actions">
            <button type="button" class="btn btn-ghost btn-sm" @click="clearText">
              <AppIcon name="trash" />
              清空
            </button>
            <button type="button" class="btn btn-primary" :disabled="state.busy === 'dataset'" @click="submitText">
              <span v-if="state.busy === 'dataset'" class="spinner"></span>
              <AppIcon v-else name="check" />
              解析并载入
            </button>
          </div>
        </div>

        <div class="note info stacked">
          <AppIcon name="info" />
          <span>支持 CSV / TSV。缺失值会以基因均值填补；检测到原始计数时自动执行 log2(x+1) 转换。</span>
        </div>
      </Panel>

      <Panel en="Dataset Overview" zh="数据集概览">
        <template #actions>
          <span v-if="dataset" class="chip">{{ groups.length }} groups</span>
        </template>

        <div v-if="!dataset" class="empty">
          <div class="glyph"><AppIcon name="grid" /></div>
          <h4>还没有载入数据</h4>
          <p>载入内置示例矩阵即可一键跑通全流程，也可以上传自己的 CSV / TSV 表达矩阵。</p>
          <div class="empty-actions">
            <button type="button" class="btn btn-primary btn-sm" @click="loadDemo">
              <AppIcon name="spark" />
              载入示例
            </button>
            <button type="button" class="btn btn-sm" @click="pickFile">
              <AppIcon name="upload" />
              上传文件
            </button>
          </div>
        </div>

        <template v-else>
          <div class="dataset-head">
            <div class="dataset-name">{{ state.datasetLabel }}</div>
            <div class="tag-row">
              <span class="badge badge-violet">{{ report.scale === 'raw' ? '原始计数' : 'log2 表达量' }}</span>
              <span v-if="report.transformed" class="badge badge-amber">已 log2 转换</span>
              <span class="badge badge-teal">{{ report.gene_count }} × {{ report.sample_count }}</span>
            </div>
          </div>

          <div class="group-list">
            <div v-for="group in groups" :key="group.name" class="group-row">
              <div class="group-head">
                <span class="group-dot" :style="{ background: groupColor(group.name, groupNames) }"></span>
                <span class="group-name">{{ group.name }}</span>
                <span class="group-count">{{ group.samples.length }} samples</span>
              </div>
              <div class="sample-pills">
                <span v-for="sample in group.samples" :key="sample" class="sample-pill">{{ sample }}</span>
              </div>
            </div>
          </div>

          <div class="kv-grid">
            <div class="kv"><span class="kv-label">缺失填补</span><span class="kv-value">{{ report.missing_cells || 0 }}</span></div>
            <div class="kv"><span class="kv-label">无效单元格</span><span class="kv-value">{{ report.invalid_cells || 0 }}</span></div>
            <div class="kv"><span class="kv-label">重复 ID</span><span class="kv-value">{{ report.duplicate_ids || 0 }}</span></div>
            <div class="kv"><span class="kv-label">跳过行</span><span class="kv-value">{{ report.skipped_rows || 0 }}</span></div>
            <div class="kv"><span class="kv-label">数值范围</span><span class="kv-value">{{ report.min }} – {{ report.max }}</span></div>
            <div class="kv"><span class="kv-label">均值</span><span class="kv-value">{{ report.mean }}</span></div>
          </div>

          <div v-if="report.warnings && report.warnings.length" class="note stacked">
            <AppIcon name="alert" />
            <span>{{ report.warnings[0] }}<template v-if="report.warning_count > 1">（共 {{ report.warning_count }} 条提示）</template></span>
          </div>

          <button type="button" class="btn btn-primary full" :disabled="state.busy === 'diff'" @click="startAnalysis">
            <span v-if="state.busy === 'diff'" class="spinner"></span>
            <AppIcon v-else name="activity" />
            开始差异分析
          </button>
        </template>
      </Panel>
    </div>

    <Panel v-if="dataset" en="Matrix Preview" zh="矩阵预览">
      <template #actions>
        <span class="panel-hint">前 10 行 · 单元格按行 z-score 着色</span>
      </template>
      <div class="panel-body flush matrix-table-wrap">
        <table class="matrix-table">
          <thead>
            <tr>
              <th>Gene</th>
              <th v-for="sample in dataset.samples" :key="sample">{{ sample }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="row in previewRows" :key="row.gene">
              <td class="gene-col">{{ row.gene }}</td>
              <td v-for="(cell, index) in row.cells" :key="index">
                <span class="matrix-cell" :style="{ background: cell.background }">{{ cell.value }}</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </Panel>

    <Panel en="Analysis Pipeline" zh="分析流程">
      <template #actions>
        <span class="panel-hint">点击任意步骤进入对应模块</span>
      </template>

      <div class="pipeline">
        <button
          v-for="step in pipeline"
          :key="step.key"
          type="button"
          class="pipe-step"
          :class="{ done: step.done }"
          @click="setView(step.key)"
        >
          <span class="pipe-top">
            <span class="pipe-index">STEP {{ step.index }}</span>
            <span class="pipe-icon"><AppIcon :name="step.icon" /></span>
          </span>
          <span class="pipe-name">{{ step.name }}</span>
          <span class="pipe-zh">{{ step.zh }}</span>
          <span class="pipe-desc">{{ step.desc }}</span>
          <span v-if="step.done" class="badge badge-teal pipe-badge">已完成</span>
          <span v-else class="badge badge-dim pipe-badge">待运行</span>
        </button>
      </div>
    </Panel>

    <div class="footnote mono">
      FLASK + PURE PYTHON STATISTICS · OFFLINE ANNOTATION LIBRARY · 2026
    </div>
  </div>
</template>

<style scoped>
.hero {
  position: relative;
  padding: 38px 40px 44px;
  border-radius: 20px;
  border: 1px solid rgba(139, 92, 246, 0.24);
  background:
    radial-gradient(900px 420px at -8% -40%, rgba(139, 92, 246, 0.26), transparent 62%),
    radial-gradient(700px 420px at 108% 0%, rgba(45, 212, 191, 0.12), transparent 58%),
    linear-gradient(160deg, rgba(20, 26, 40, 0.96), rgba(9, 12, 19, 0.97));
  overflow: hidden;
  box-shadow: 0 30px 80px -40px rgba(0, 0, 0, 0.95), inset 0 1px 0 rgba(255, 255, 255, 0.06);
}

.hero-copy {
  position: relative;
  z-index: 2;
  max-width: 590px;
}

.hero-eyebrow {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-size: 9.5px;
  letter-spacing: 0.24em;
  color: #9b8fc2;
  font-weight: 650;
}

.hero-eyebrow .dot {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: var(--violet-2);
  box-shadow: 0 0 10px var(--violet);
}

.hero h1 {
  margin-top: 16px;
  font-size: clamp(34px, 4.4vw, 46px);
  line-height: 1.03;
  letter-spacing: -0.035em;
  font-weight: 600;
}

.hero h1 .accent {
  background: linear-gradient(96deg, #ddd6fe 4%, #a78bfa 42%, #2dd4bf 96%);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}

.hero p {
  margin-top: 16px;
  max-width: 48ch;
  font-size: 13px;
  line-height: 1.75;
  color: #a9b5c8;
}

.hero-actions {
  display: flex;
  gap: 10px;
  margin-top: 22px;
  flex-wrap: wrap;
}

.hero-chips {
  display: flex;
  gap: 8px;
  margin-top: 22px;
  flex-wrap: wrap;
}

.hero-visual {
  position: absolute;
  right: 52px;
  top: 50%;
  transform: translateY(-50%);
  z-index: 1;
  width: 380px;
}

.hero-halo {
  position: absolute;
  inset: -34px;
  background: radial-gradient(circle at 50% 45%, rgba(139, 92, 246, 0.24), transparent 68%);
  filter: blur(26px);
}

.hero-frame {
  position: relative;
  padding: 12px 12px 8px;
  border-radius: 16px;
  border: 1px solid rgba(139, 92, 246, 0.22);
  background: rgba(8, 11, 18, 0.66);
  box-shadow: 0 26px 60px -30px rgba(0, 0, 0, 0.9), inset 0 1px 0 rgba(255, 255, 255, 0.05);
  backdrop-filter: blur(6px);
}

.float-badge {
  position: absolute;
  display: flex;
  flex-direction: column;
  gap: 1px;
  padding: 7px 11px;
  border-radius: 10px;
  border: 1px solid rgba(139, 92, 246, 0.28);
  background: rgba(10, 14, 22, 0.94);
  box-shadow: 0 16px 32px -18px rgba(0, 0, 0, 0.9);
}

.float-badge b {
  font-family: var(--mono);
  font-size: 15px;
  font-weight: 500;
  color: #c4b5fd;
  line-height: 1.1;
}

.float-badge span {
  font-family: var(--mono);
  font-size: 7.5px;
  letter-spacing: 0.16em;
  color: var(--muted);
}

.float-badge.genes {
  left: -18px;
  top: 30px;
}

.float-badge.samples {
  right: -14px;
  bottom: 34px;
  border-color: rgba(45, 212, 191, 0.3);
}

.float-badge.samples b {
  color: #7eead9;
}

.stacked {
  margin-top: 12px;
}

.dataset-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
  margin-bottom: 12px;
}

.dataset-name {
  font-size: 13px;
  font-weight: 600;
  letter-spacing: -0.01em;
}

.full {
  width: 100%;
  margin-top: 14px;
}

.pipe-badge {
  align-self: flex-start;
  margin-top: 6px;
}

.footnote {
  text-align: center;
  font-size: 9px;
  letter-spacing: 0.22em;
  color: #4c5568;
  padding: 4px 0 10px;
}

@media (max-width: 1180px) {
  .hero-copy {
    max-width: calc(100% - 320px);
  }
  .hero-visual {
    right: 16px;
    width: 300px;
  }
}

@media (max-width: 980px) {
  .hero {
    padding: 30px 24px 34px;
  }
  .hero-copy {
    max-width: calc(100% - 150px);
  }
  .hero-visual {
    width: 250px;
    opacity: 0.32;
    right: -30px;
  }
  .float-badge {
    display: none;
  }
}

@media (max-width: 760px) {
  .hero-copy {
    max-width: none;
  }
  .hero-visual {
    display: none;
  }
}
</style>
