<script setup>
import { computed, onMounted, ref } from 'vue'
import Panel from '../components/Panel.vue'
import AppIcon from '../components/AppIcon.vue'
import EnrichBar from '../components/EnrichBar.vue'
import EnrichBubble from '../components/EnrichBubble.vue'
import { state, runDiff, runEnrich, setEnrichDb, setEnrichSet, setView } from '../store'
import { fmtNumber, fmtP, fmtPct } from '../utils'

const selected = ref(null)
const busy = computed(() => state.busy === 'enrich')
const diff = computed(() => state.diff)
const enrich = computed(() => state.enrich)

const setOptions = [
  { key: 'up', label: '上调' },
  { key: 'down', label: '下调' },
  { key: 'all', label: '全部差异基因' },
]

const counts = computed(() => ({
  up: diff.value?.summary.up || 0,
  down: diff.value?.summary.down || 0,
  all: (diff.value?.summary.up || 0) + (diff.value?.summary.down || 0),
}))

const significantTerms = computed(() =>
  enrich.value ? enrich.value.terms.filter((term) => term.q <= 0.2).length : 0
)

const coverage = computed(() => {
  if (!enrich.value || !enrich.value.query_size) return '—'
  return fmtPct((enrich.value.annotated_query / enrich.value.query_size) * 100, 1)
})

const bestQ = computed(() => enrich.value?.terms?.[0]?.q)

async function changeDb(database) {
  selected.value = null
  await setEnrichDb(database)
}

async function changeSet(key) {
  selected.value = null
  await setEnrichSet(key)
}

async function rerun() {
  selected.value = null
  await runEnrich(true)
}

async function startDefault() {
  const ok = await runDiff()
  if (ok) await runEnrich()
}

function toggleTerm(term) {
  selected.value = selected.value?.id === term.id ? null : term
}

onMounted(() => {
  if (diff.value && !enrich.value) runEnrich()
})
</script>

<template>
  <div class="view">
    <div class="page-head">
      <div>
        <h2>Functional Enrichment <span class="zh">功能富集</span></h2>
        <p>对差异基因集进行超几何检验，在内置 GO / KEGG 注释库中寻找显著富集的条目，并用条形图与气泡图展示富集强度。</p>
      </div>
      <div v-if="enrich" class="head-actions">
        <span class="chip">{{ enrich.database }} · {{ enrich.terms.length }} terms</span>
      </div>
    </div>

    <Panel v-if="!diff" en="Upstream Required" zh="需要先完成差异分析">
      <div class="empty">
        <div class="glyph"><AppIcon name="pathway" /></div>
        <h4>还没有可用的差异基因</h4>
        <p>功能富集需要先得到差异基因列表。使用默认参数运行一次差异分析即可。</p>
        <div class="empty-actions">
          <button type="button" class="btn btn-primary btn-sm" :disabled="state.busy === 'diff'" @click="startDefault">
            <span v-if="state.busy === 'diff'" class="spinner"></span>
            <AppIcon v-else name="play" />
            使用默认参数运行
          </button>
          <button type="button" class="btn btn-sm" @click="setView('diff')">
            <AppIcon name="activity" />
            前往差异表达
          </button>
        </div>
      </div>
    </Panel>

    <template v-else>
      <Panel en="Enrichment Setup" zh="富集设置">
        <template #actions>
          <span class="panel-hint">Hypergeometric · BH</span>
        </template>

        <div class="setup-row">
          <div class="setup-block">
            <span class="setup-label">Annotation source</span>
            <div class="segmented">
              <button type="button" :class="{ active: state.enrichDb === 'GO' }" @click="changeDb('GO')">GO</button>
              <button type="button" :class="{ active: state.enrichDb === 'KEGG' }" @click="changeDb('KEGG')">KEGG</button>
            </div>
          </div>

          <div class="setup-block">
            <span class="setup-label">Gene set</span>
            <div class="segmented">
              <button
                v-for="option in setOptions"
                :key="option.key"
                type="button"
                :class="{ active: state.enrichSet === option.key }"
                @click="changeSet(option.key)"
              >
                {{ option.label }} · {{ counts[option.key] }}
              </button>
            </div>
          </div>

          <button type="button" class="btn btn-primary setup-run" :disabled="busy" @click="rerun">
            <span v-if="busy" class="spinner"></span>
            <AppIcon v-else name="refresh" />
            重新计算
          </button>
        </div>

        <div class="note info setup-note">
          <AppIcon name="info" />
          <span>背景基因集为当前表达矩阵的全部基因；注释库内置在本地，包含 {{ enrich?.background_size || '—' }} 个基因的功能注释，不访问外部数据库。</span>
        </div>
      </Panel>

      <div v-if="enrich" class="stat-grid">
        <div class="stat">
          <div class="label">Query Genes</div>
          <div class="value">{{ fmtNumber(enrich.query_size) }}<small>genes</small></div>
          <div class="foot">当前基因集大小</div>
        </div>
        <div class="stat accent-teal">
          <div class="label">Annotated</div>
          <div class="value teal">{{ coverage }}</div>
          <div class="foot">有注释的查询基因</div>
        </div>
        <div class="stat accent-amber">
          <div class="label">Significant Terms</div>
          <div class="value amber">{{ significantTerms }}<small>q ≤ 0.2</small></div>
          <div class="foot">共检验 {{ enrich.terms.length }} 条</div>
        </div>
        <div class="stat accent-rose">
          <div class="label">Best q</div>
          <div class="value rose">{{ bestQ !== undefined ? fmtP(bestQ) : '—' }}</div>
          <div class="foot">{{ enrich.database }} 富集最显著条目</div>
        </div>
      </div>

      <div v-if="busy && !enrich" class="loading-panel">
        <span class="spinner"></span>
        正在计算富集结果…
      </div>

      <template v-if="enrich">
        <div v-if="enrich.terms.length" class="grid-2">
          <Panel en="Enrichment Bar" zh="富集条形图">
            <template #actions>
              <span class="panel-hint">−log10(q) 越高越显著</span>
            </template>
            <EnrichBar :terms="enrich.terms" />
          </Panel>

          <Panel en="Enrichment Bubble" zh="富集气泡图">
            <template #actions>
              <span class="panel-hint">大小 · 命中基因数</span>
            </template>
            <EnrichBubble :terms="enrich.terms" />
          </Panel>
        </div>

        <Panel v-if="enrich.terms.length" en="Enriched Terms" zh="富集条目">
          <template #actions>
            <span class="panel-hint">点击行查看命中基因</span>
          </template>

          <div class="table-scroll">
            <table class="data-table term-table">
              <thead>
                <tr>
                  <th>Term</th>
                  <th>名称</th>
                  <th>来源</th>
                  <th class="num">命中 / 背景</th>
                  <th>Gene Ratio</th>
                  <th class="num">Fold</th>
                  <th class="num">p</th>
                  <th class="num">q</th>
                </tr>
              </thead>
              <tbody>
                <tr
                  v-for="term in enrich.terms"
                  :key="term.id"
                  class="term-row"
                  :class="{ active: selected && selected.id === term.id }"
                  @click="toggleTerm(term)"
                >
                  <td class="gene-name">{{ term.id }}</td>
                  <td class="wrap term-name">{{ term.name_zh }}</td>
                  <td>
                    <span class="badge" :class="term.source === 'GO' ? 'badge-violet' : 'badge-teal'">{{ term.source }}</span>
                  </td>
                  <td class="num">{{ term.count }} / {{ term.term_size }}</td>
                  <td>
                    <div class="ratio-bar">
                      <div class="track"><span :style="{ width: `${Math.min(100, term.ratio * 100)}%` }"></span></div>
                      <span class="ratio-text">{{ (term.ratio * 100).toFixed(0) }}%</span>
                    </div>
                  </td>
                  <td class="num">{{ term.fold.toFixed(2) }}</td>
                  <td class="num">{{ fmtP(term.p) }}</td>
                  <td class="num">{{ fmtP(term.q) }}</td>
                </tr>
              </tbody>
            </table>
          </div>

          <template #footer>
            <div v-if="selected" class="term-detail">
              <div class="term-detail-head">
                <span class="gene-name">{{ selected.id }}</span>
                <span class="term-detail-name">{{ selected.name_zh }}</span>
                <span class="badge badge-dim">{{ selected.category }}</span>
                <span class="badge" :class="selected.q <= 0.2 ? 'badge-teal' : 'badge-dim'">q = {{ fmtP(selected.q) }}</span>
              </div>
              <div class="sample-pills">
                <span v-for="gene in selected.genes" :key="gene" class="sample-pill">{{ gene }}</span>
              </div>
            </div>
            <div v-else class="table-foot">
              <span class="panel-hint">q ≤ 0.2 视为显著 · 所有条目均经过 Benjamini-Hochberg 校正</span>
            </div>
          </template>
        </Panel>

        <Panel v-else en="No Enrichment" zh="暂无可展示的富集条目">
          <div class="empty">
            <div class="glyph"><AppIcon name="filter" /></div>
            <h4>当前基因集没有富集条目</h4>
            <p>可以尝试切换基因集、降低差异分析阈值，或改用另一种注释来源。</p>
            <div class="empty-actions">
              <button type="button" class="btn btn-sm" @click="changeDb(state.enrichDb === 'GO' ? 'KEGG' : 'GO')">
                <AppIcon name="swap" />
                切换 {{ state.enrichDb === 'GO' ? 'KEGG' : 'GO' }}
              </button>
              <button type="button" class="btn btn-sm" @click="setView('diff')">
                <AppIcon name="activity" />
                调整差异阈值
              </button>
            </div>
          </div>
        </Panel>
      </template>
    </template>
  </div>
</template>

<style scoped>
.setup-row {
  display: flex;
  align-items: flex-end;
  gap: 20px;
  flex-wrap: wrap;
}

.setup-block {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.setup-label {
  font-size: 9.5px;
  letter-spacing: 0.16em;
  text-transform: uppercase;
  color: var(--muted);
  font-weight: 650;
}

.setup-run {
  margin-left: auto;
}

.setup-note {
  margin-top: 14px;
}

.loading-panel {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 18px 20px;
  border-radius: 12px;
  border: 1px solid var(--line);
  background: rgba(148, 163, 184, 0.04);
  font-size: 12px;
  color: var(--text-dim);
}

.term-row {
  cursor: pointer;
}

.term-row.active td {
  background: rgba(139, 92, 246, 0.08);
}

.term-name {
  font-family: var(--sans);
  font-size: 11px;
  color: #a9b5c8;
}

.ratio-text {
  font-family: var(--mono);
  font-size: 9px;
  color: var(--muted);
}

.term-detail {
  padding: 13px 20px 15px;
  border-top: 1px solid var(--line);
  background: rgba(139, 92, 246, 0.04);
}

.term-detail-head {
  display: flex;
  align-items: center;
  gap: 9px;
  flex-wrap: wrap;
  margin-bottom: 9px;
}

.term-detail-name {
  font-size: 11.5px;
  color: var(--text-dim);
}

.table-foot {
  padding: 12px 20px;
  border-top: 1px solid var(--line);
}
</style>
