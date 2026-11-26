<script setup>
import { computed, onMounted } from 'vue'
import Panel from '../components/Panel.vue'
import AppIcon from '../components/AppIcon.vue'
import PcaPlot from '../components/PcaPlot.vue'
import CorrHeatmap from '../components/CorrHeatmap.vue'
import ExpressionHeatmap from '../components/ExpressionHeatmap.vue'
import ProfileChart from '../components/ProfileChart.vue'
import { state, runDiff, runPatterns, setView } from '../store'
import { fmtNumber, groupColor } from '../utils'

const dataset = computed(() => state.dataset)
const diff = computed(() => state.diff)
const patterns = computed(() => state.patterns)
const busy = computed(() => state.busy === 'patterns')
const groups = computed(() => dataset.value?.groups || [])
const groupNames = computed(() => groups.value.map((group) => group.name))

const sampleGroups = computed(() => {
  if (!dataset.value) return []
  const mapping = {}
  groups.value.forEach((group) => {
    group.samples.forEach((sample) => {
      mapping[sample] = group.name
    })
  })
  return dataset.value.samples.map((sample) => mapping[sample] || 'Group')
})

const themeMap = computed(() => {
  const mapping = {}
  if (diff.value) {
    diff.value.genes.forEach((item) => {
      mapping[item.gene] = item.theme?.name_zh || ''
    })
  }
  return mapping
})

async function refresh() {
  await runPatterns(true)
}

async function startDefault() {
  const ok = await runDiff()
  if (ok) await runPatterns()
}

onMounted(() => {
  if (diff.value && !patterns.value) runPatterns()
})
</script>

<template>
  <div class="view">
    <div class="page-head">
      <div>
        <h2>Expression Patterns <span class="zh">表达模式</span></h2>
        <p>从样本层面理解差异：PCA 展示整体分组结构，相关性热图检查样本一致性，差异基因热图与表达轮廓呈现上调 / 下调模式。</p>
      </div>
      <div v-if="patterns" class="head-actions">
        <span class="chip">PC1 {{ patterns.pca.explained[0].toFixed(1) }}%</span>
        <span class="chip">PC2 {{ patterns.pca.explained[1].toFixed(1) }}%</span>
      </div>
    </div>

    <Panel v-if="!diff" en="Upstream Required" zh="需要先完成差异分析">
      <div class="empty">
        <div class="glyph"><AppIcon name="scatter" /></div>
        <h4>还没有差异分析结果</h4>
        <p>表达模式页面会挑选差异最显著的 40 个基因绘制热图，并基于高变基因计算样本 PCA。</p>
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
      <div v-if="patterns" class="stat-grid">
        <div class="stat">
          <div class="label">PCA Genes</div>
          <div class="value">{{ fmtNumber(patterns.pca.gene_count) }}<small>HVG</small></div>
          <div class="foot">高变基因用于降维</div>
        </div>
        <div class="stat accent-teal">
          <div class="label">PC1 Variance</div>
          <div class="value teal">{{ patterns.pca.explained[0].toFixed(1) }}<small>%</small></div>
          <div class="foot">第一主成分</div>
        </div>
        <div class="stat accent-blue">
          <div class="label">PC2 Variance</div>
          <div class="value blue">{{ patterns.pca.explained[1].toFixed(1) }}<small>%</small></div>
          <div class="foot">第二主成分</div>
        </div>
        <div class="stat accent-amber">
          <div class="label">Heatmap Genes</div>
          <div class="value">{{ fmtNumber(patterns.heatmap.genes.length) }}<small>genes</small></div>
          <div class="foot">{{ patterns.heatmap.samples.length }} 个样本 · z-score</div>
        </div>
      </div>

      <div v-if="busy && !patterns" class="loading-panel">
        <span class="spinner"></span>
        正在计算 PCA、相关性与热图…
      </div>

      <div v-if="patterns" class="grid-2">
        <Panel en="Sample PCA" zh="样本主成分分析">
          <template #actions>
            <span class="panel-hint">top {{ patterns.pca.gene_count }} variable genes</span>
          </template>
          <PcaPlot :points="patterns.pca.points" :explained="patterns.pca.explained" />
          <div class="note info chart-note">
            <AppIcon name="info" />
            <span>同组样本越聚集、两组间距离越大，说明处理效应越强。PC1 解释 {{ patterns.pca.explained[0].toFixed(1) }}% 的总方差。</span>
          </div>
        </Panel>

        <Panel en="Sample Correlation" zh="样本相关性">
          <template #actions>
            <span class="panel-hint">Pearson · 全基因</span>
          </template>
          <CorrHeatmap
            :samples="patterns.correlation.samples"
            :groups="patterns.correlation.groups"
            :values="patterns.correlation.values"
          />
          <div class="note info chart-note">
            <AppIcon name="info" />
            <span>组内相关系数应接近 1；若某个样本明显偏低，可能需要检查该样本的质量或离群情况。</span>
          </div>
        </Panel>
      </div>

      <Panel v-if="patterns" en="Expression Heatmap" zh="差异基因表达热图">
        <template #actions>
          <div class="heat-legend">
            <span>z = −2.5</span>
            <span class="bar"></span>
            <span>z = +2.5</span>
            <span class="badge badge-dim">按行标准化</span>
          </div>
          <button type="button" class="btn btn-sm btn-ghost" :disabled="busy" @click="refresh">
            <AppIcon name="refresh" />
            重新计算
          </button>
        </template>
        <ExpressionHeatmap
          :genes="patterns.heatmap.genes"
          :samples="patterns.heatmap.samples"
          :groups="patterns.heatmap.groups"
          :z="patterns.heatmap.z"
          :raw="patterns.heatmap.raw"
        />
      </Panel>

      <Panel v-if="patterns && patterns.profiles.length" en="Gene Profiles" zh="代表性基因表达轮廓">
        <template #actions>
          <span class="panel-hint">Top {{ patterns.profiles.length }} · 按 q 值排序</span>
        </template>
        <div class="profile-grid">
          <div v-for="profile in patterns.profiles" :key="profile.gene" class="profile-card">
            <div class="profile-head">
              <span class="profile-gene">{{ profile.gene }}</span>
              <span class="profile-theme">{{ themeMap[profile.gene] }}</span>
            </div>
            <ProfileChart
              :gene="profile.gene"
              :values="profile.values"
              :samples="dataset.samples"
              :sample-groups="sampleGroups"
              :group-names="groupNames"
            />
          </div>
        </div>
        <div class="legend profile-legend">
          <span v-for="name in groupNames" :key="name" class="legend-item">
            <i class="legend-swatch" :style="{ background: groupColor(name, groupNames) }"></i>{{ name }}
          </span>
          <span class="legend-hint">虚线为该组均值 · 数据为 log2 表达量</span>
        </div>
      </Panel>

      <div v-if="!patterns && !busy" class="note">
        <AppIcon name="alert" />
        <span>未能生成表达模式结果，请确认数据集中至少包含两个分组，或重新运行差异分析。</span>
      </div>
    </template>
  </div>
</template>

<style scoped>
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

.chart-note {
  margin-top: 14px;
}

.profile-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 10px;
}

.profile-card {
  padding: 11px 12px 6px;
  border-radius: 12px;
  border: 1px solid var(--line);
  background: rgba(148, 163, 184, 0.035);
}

.profile-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 2px;
}

.profile-gene {
  font-family: var(--mono);
  font-size: 11.5px;
  color: var(--text);
}

.profile-theme {
  font-size: 9px;
  color: var(--muted);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.profile-legend {
  margin-top: 12px;
}
</style>
