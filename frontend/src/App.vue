<script setup>
import { computed } from 'vue'
import { NAV, state, loadDemo, setView } from './store'
import AppIcon from './components/AppIcon.vue'
import WorkspaceView from './views/WorkspaceView.vue'
import DiffView from './views/DiffView.vue'
import PatternsView from './views/PatternsView.vue'
import EnrichView from './views/EnrichView.vue'
import MethodsView from './views/MethodsView.vue'

const VIEWS = {
  workspace: WorkspaceView,
  diff: DiffView,
  patterns: PatternsView,
  enrich: EnrichView,
  methods: MethodsView,
}

const current = computed(() => NAV.find((item) => item.key === state.view) || NAV[0])
const activeView = computed(() => VIEWS[state.view])
const dataset = computed(() => state.dataset)

function navMeta(key) {
  if (key === 'diff' && state.diff) return String(state.diff.summary.significant)
  if (key === 'patterns' && state.patterns) return String(state.patterns.pca.points.length)
  if (key === 'enrich' && state.enrich) return String(state.enrich.terms.length)
  return ''
}
</script>

<template>
  <div class="shell">
    <aside class="sidebar">
      <div class="brand">
        <div class="brand-mark">
          <AppIcon name="grid" />
        </div>
        <div class="brand-text">
          <div class="brand-name">ATLAS</div>
          <div class="brand-sub">转录组差异表达与功能富集</div>
        </div>
      </div>

      <nav class="nav">
        <div class="nav-label">Workflow · 分析流程</div>
        <button
          v-for="item in NAV"
          :key="item.key"
          type="button"
          class="nav-item"
          :class="{ active: state.view === item.key }"
          @click="setView(item.key)"
        >
          <AppIcon :name="item.icon" />
          <span class="nav-text">
            <span class="nav-en">{{ item.en }}</span>
            <span class="nav-zh">{{ item.index }} · {{ item.zh }}</span>
          </span>
          <span v-if="navMeta(item.key)" class="nav-meta">{{ navMeta(item.key) }}</span>
        </button>
      </nav>

      <div class="sidebar-foot">
        <div class="status-card">
          <div class="status-line"><span class="pulse-dot"></span>本地计算 · 数据不出本机</div>
          <div class="status-meta">
            FLASK · VUE 3 · 手写 SVG<br />
            {{ dataset ? `${dataset.genes.length} genes × ${dataset.samples.length} samples` : 'v2.0.0 / 期末拓展' }}
          </div>
        </div>
      </div>
    </aside>

    <div class="main">
      <header class="topbar">
        <div class="topbar-title">
          <span class="eyebrow">Workflow {{ current.index }} / 05</span>
          <h1>
            {{ current.en }}
            <span class="zh">{{ current.zh }}</span>
          </h1>
        </div>
        <div class="topbar-actions">
          <span v-if="dataset" class="chip">
            <span class="dot"></span>
            {{ dataset.genes.length }} × {{ dataset.samples.length }}
          </span>
          <button type="button" class="btn btn-ghost" :disabled="state.busy === 'dataset'" @click="loadDemo">
            <span v-if="state.busy === 'dataset'" class="spinner"></span>
            <AppIcon v-else name="spark" />
            <span>载入示例</span>
          </button>
        </div>
      </header>

      <div class="content">
        <component :is="activeView" />
      </div>
    </div>

    <div v-if="state.toast" :key="state.toast.id" class="toast" :class="state.toast.type">
      <AppIcon :name="state.toast.type === 'ok' ? 'check' : 'alert'" />
      <span>{{ state.toast.message }}</span>
    </div>
  </div>
</template>

<style scoped>
.brand-text {
  min-width: 0;
}
</style>
