<script setup>
import { computed, ref } from 'vue'
import Panel from '../components/Panel.vue'
import AppIcon from '../components/AppIcon.vue'
import VolcanoPlot from '../components/VolcanoPlot.vue'
import { state, runDiff, setView, loadDemo } from '../store'
import { downloadText, fmtNumber, fmtP, fmtSigned, groupColor } from '../utils'

const search = ref('')
const filter = ref('all')

const dataset = computed(() => state.dataset)
const diff = computed(() => state.diff)
const groups = computed(() => (dataset.value?.groups || []).map((group) => group.name))
const groupNames = computed(() => groups.value)
const busy = computed(() => state.busy === 'diff')

const dirty = computed(() => {
  if (!diff.value || !state.appliedParams) return false
  const applied = state.appliedParams
  return (
    applied.control !== state.params.control ||
    applied.treatment !== state.params.treatment ||
    Number(applied.log2fc) !== Number(state.params.log2fc) ||
    Number(applied.qvalue) !== Number(state.params.qvalue)
  )
})

const rows = computed(() => {
  if (!diff.value) return []
  const keyword = search.value.trim().toLowerCase()
  return diff.value.genes
    .filter((item) => {
      if (filter.value === 'up' && item.direction !== 'up') return false
      if (filter.value === 'down' && item.direction !== 'down') return false
      if (!keyword) return true
      return (
        item.gene.toLowerCase().includes(keyword) ||
        (item.theme?.name_zh || '').toLowerCase().includes(keyword) ||
        (item.theme?.name || '').toLowerCase().includes(keyword)
      )
    })
    .slice(0, 90)
})

function exportCsv() {
  if (!diff.value) return
  const header = ['gene', 'theme', 'log2fc', 'control_mean', 'treatment_mean', 'p_value', 'q_value', 'direction']
  const lines = diff.value.genes.map((item) => [
    item.gene,
    item.theme?.name_zh || '',
    item.log2fc,
    item.control_mean,
    item.treatment_mean,
    item.p,
    item.q,
    item.direction,
  ])
  const filename = `diffexp_${state.params.control}_vs_${state.params.treatment}.csv`
  downloadText(filename, [header, ...lines].map((row) => row.join(',')).join('\n'))
}

function directionLabel(item) {
  if (item.direction === 'up') return '上调'
  if (item.direction === 'down') return '下调'
  return '不显著'
}

function directionClass(item) {
  if (item.direction === 'up') return 'badge-rose'
  if (item.direction === 'down') return 'badge-blue'
  return 'badge-dim'
}
</script>

<template>
  <div class="view">
    <div class="page-head">
      <div>
        <h2>Differential Expression <span class="zh">差异表达分析</span></h2>
        <p>对每个基因计算处理组相对对照组的 log2 fold change，使用 Welch t 检验评估显著性，并以 Benjamini-Hochberg 方法控制假发现率。</p>
      </div>
      <div v-if="diff" class="head-actions">
        <span class="chip">{{ diff.groups.control }} → {{ diff.groups.treatment }}</span>
        <span class="badge badge-violet">q ≤ {{ diff.thresholds.q }}</span>
      </div>
    </div>

    <Panel v-if="!dataset" en="No Dataset" zh="尚未载入数据">
      <div class="empty">
        <div class="glyph"><AppIcon name="activity" /></div>
        <h4>先载入一份表达矩阵</h4>
        <p>差异分析需要基因 × 样本的表达矩阵。可以直接使用内置示例数据，或前往数据工作台上传文件。</p>
        <div class="empty-actions">
          <button type="button" class="btn btn-primary btn-sm" @click="loadDemo">
            <AppIcon name="spark" />
            载入示例矩阵
          </button>
          <button type="button" class="btn btn-sm" @click="setView('workspace')">
            <AppIcon name="grid" />
            前往数据工作台
          </button>
        </div>
      </div>
    </Panel>

    <template v-else>
      <Panel en="Test Parameters" zh="检验参数">
        <template #actions>
          <span class="panel-hint">双样本 · 双尾</span>
        </template>

        <div class="form-row">
          <div class="field">
            <label>Control group</label>
            <select v-model="state.params.control" class="select">
              <option v-for="name in groups" :key="name" :value="name">{{ name }}</option>
            </select>
          </div>
          <div class="field">
            <label>Treatment group</label>
            <select v-model="state.params.treatment" class="select">
              <option v-for="name in groups" :key="name" :value="name">{{ name }}</option>
            </select>
          </div>
          <div class="field">
            <label>|log2FC| ≥</label>
            <input v-model.number="state.params.log2fc" class="input" type="number" min="0" max="10" step="0.1" />
          </div>
          <div class="field">
            <label>q value ≤</label>
            <input v-model.number="state.params.qvalue" class="input" type="number" min="0" max="1" step="0.01" />
          </div>
          <button type="button" class="btn btn-primary" :disabled="busy" @click="runDiff">
            <span v-if="busy" class="spinner"></span>
            <AppIcon v-else name="play" />
            运行差异分析
          </button>
        </div>

        <div class="param-foot">
          <div class="legend">
            <span class="legend-item"><i class="legend-swatch" :style="{ background: groupColor(state.params.control, groupNames) }"></i>{{ state.params.control }}</span>
            <span class="legend-item"><i class="legend-swatch" :style="{ background: groupColor(state.params.treatment, groupNames) }"></i>{{ state.params.treatment }}</span>
            <span class="legend-hint">Welch t-test · two-sided · BH FDR</span>
          </div>
          <span v-if="dirty" class="badge badge-amber">参数已修改，请重新运行</span>
        </div>
      </Panel>

      <div v-if="diff" class="stat-grid">
        <div class="stat accent-rose">
          <div class="label">Up-regulated</div>
          <div class="value rose">{{ fmtNumber(diff.summary.up) }}<small>genes</small></div>
          <div class="foot">log2FC ≥ {{ diff.thresholds.log2fc }}</div>
        </div>
        <div class="stat accent-blue">
          <div class="label">Down-regulated</div>
          <div class="value blue">{{ fmtNumber(diff.summary.down) }}<small>genes</small></div>
          <div class="foot">log2FC ≤ −{{ diff.thresholds.log2fc }}</div>
        </div>
        <div class="stat accent-teal">
          <div class="label">Significant</div>
          <div class="value teal">{{ fmtNumber(diff.summary.significant) }}<small>total</small></div>
          <div class="foot">q ≤ {{ diff.thresholds.q }}</div>
        </div>
        <div class="stat">
          <div class="label">Tested</div>
          <div class="value">{{ fmtNumber(diff.summary.total) }}<small>genes</small></div>
          <div class="foot">不显著 {{ diff.summary.ns }}</div>
        </div>
      </div>

      <Panel en="Volcano Plot" zh="火山图">
        <template #actions>
          <span class="panel-hint">x · log2 fold change &nbsp;|&nbsp; y · −log10(q)</span>
        </template>
        <VolcanoPlot
          v-if="diff"
          :genes="diff.genes"
          :fc-threshold="diff.thresholds.log2fc"
          :q-threshold="diff.thresholds.q"
        />
        <div v-else class="empty">
          <div class="glyph"><AppIcon name="activity" /></div>
          <h4>还没有差异分析结果</h4>
          <p>设置好分组与阈值后点击「运行差异分析」，火山图会自动绘制。</p>
        </div>
      </Panel>

      <Panel v-if="diff" en="Differentially Expressed Genes" zh="差异基因列表">
        <template #actions>
          <div class="toolbar">
            <div class="search-box">
              <AppIcon name="search" />
              <input v-model="search" type="text" placeholder="搜索基因 / 功能主题" />
            </div>
            <div class="segmented">
              <button type="button" :class="{ active: filter === 'all' }" @click="filter = 'all'">全部</button>
              <button type="button" :class="{ active: filter === 'up' }" @click="filter = 'up'">上调</button>
              <button type="button" :class="{ active: filter === 'down' }" @click="filter = 'down'">下调</button>
            </div>
            <button type="button" class="btn btn-sm" @click="exportCsv">
              <AppIcon name="download" />
              导出 CSV
            </button>
          </div>
        </template>

        <div class="table-scroll">
          <table class="data-table">
            <thead>
              <tr>
                <th>#</th>
                <th>Gene</th>
                <th>功能主题</th>
                <th class="num">log2FC</th>
                <th class="num">{{ state.params.control }}</th>
                <th class="num">{{ state.params.treatment }}</th>
                <th class="num">p</th>
                <th class="num">q</th>
                <th>判定</th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="item in rows"
                :key="item.gene"
                :class="item.direction === 'up' ? 'row-up' : item.direction === 'down' ? 'row-down' : ''"
              >
                <td>{{ item.rank }}</td>
                <td class="gene-name">{{ item.gene }}</td>
                <td class="theme-name">{{ item.theme?.name_zh }}</td>
                <td class="num" :style="{ color: item.log2fc > 0 ? '#fda4af' : '#93c5fd' }">{{ fmtSigned(item.log2fc, 2) }}</td>
                <td class="num">{{ item.control_mean.toFixed(2) }}</td>
                <td class="num">{{ item.treatment_mean.toFixed(2) }}</td>
                <td class="num">{{ fmtP(item.p) }}</td>
                <td class="num">{{ fmtP(item.q) }}</td>
                <td><span class="badge" :class="directionClass(item)">{{ directionLabel(item) }}</span></td>
              </tr>
            </tbody>
          </table>
        </div>

        <template #footer>
          <div class="table-foot">
            <span class="panel-hint">显示 {{ rows.length }} / {{ diff.summary.total }} 个基因 · 按 q 值升序</span>
            <div class="table-foot-actions">
              <button type="button" class="btn btn-sm" @click="setView('patterns')">
                <AppIcon name="scatter" />
                查看表达模式
              </button>
              <button type="button" class="btn btn-sm btn-primary" @click="setView('enrich')">
                <AppIcon name="pathway" />
                功能富集
              </button>
            </div>
          </div>
        </template>
      </Panel>

      <div v-if="!diff" class="note info">
        <AppIcon name="info" />
        <span>提示：默认阈值为 |log2FC| ≥ 1 且 q ≤ 0.05。调整阈值不会自动重算，点击「运行差异分析」后结果才会更新。</span>
      </div>
    </template>
  </div>
</template>

<style scoped>
.page-head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 16px;
  padding: 2px 2px 0;
  flex-wrap: wrap;
}

.param-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-top: 14px;
  flex-wrap: wrap;
}

.table-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 12px 20px;
  border-top: 1px solid var(--line);
  flex-wrap: wrap;
}

.table-foot-actions {
  display: flex;
  gap: 8px;
}
</style>
