import { reactive } from 'vue'
import { api } from './api'

export const NAV = [
  { key: 'workspace', en: 'Dataset Workspace', zh: '数据工作台', icon: 'grid', index: '01' },
  { key: 'diff', en: 'Differential Expression', zh: '差异表达', icon: 'activity', index: '02' },
  { key: 'patterns', en: 'Expression Patterns', zh: '表达模式', icon: 'scatter', index: '03' },
  { key: 'enrich', en: 'Functional Enrichment', zh: '功能富集', icon: 'pathway', index: '04' },
  { key: 'methods', en: 'Methods & Notes', zh: '方法说明', icon: 'book', index: '05' },
]

export const state = reactive({
  view: 'workspace',
  dataset: null,
  datasetLabel: '',
  busy: null,
  diff: null,
  appliedParams: null,
  patterns: null,
  enrich: null,
  enrichDb: 'GO',
  enrichSet: 'up',
  params: { control: '', treatment: '', log2fc: 1, qvalue: 0.05 },
  toast: null,
})

let toastTimer = null

export function notify(message, type = 'error') {
  state.toast = { message, type, id: Date.now() }
  clearTimeout(toastTimer)
  toastTimer = setTimeout(() => {
    state.toast = null
  }, 3800)
}

export function setView(view) {
  state.view = view
}

function pickGroups(groups) {
  const names = groups.map((group) => group.name)
  const control =
    names.find((name) => /control|ctrl|normal|wild|wt|mock|vehicle|sham/i.test(name)) || names[0] || ''
  const treatment =
    names.find(
      (name) =>
        name !== control &&
        /treat|case|tumor|disease|mut|ko|drug|overexpress|stimulat/i.test(name)
    ) || names.find((name) => name !== control) || ''
  return { control, treatment }
}

export function snapshotParams() {
  return {
    control: state.params.control,
    treatment: state.params.treatment,
    log2fc: Number(state.params.log2fc),
    qvalue: Number(state.params.qvalue),
  }
}

function applyDataset(dataset, label) {
  state.dataset = dataset
  state.datasetLabel = label || dataset.name || '已载入数据集'
  const { control, treatment } = pickGroups(dataset.groups || [])
  state.params.control = control
  state.params.treatment = treatment
  state.params.log2fc = 1
  state.params.qvalue = 0.05
  state.diff = null
  state.appliedParams = null
  state.patterns = null
  state.enrich = null
}

export async function loadDemo() {
  if (state.busy) return false
  state.busy = 'dataset'
  try {
    const dataset = await api.demo()
    applyDataset(dataset, '内置示例 · Liver 240 × 12')
    notify('示例矩阵已载入：240 个基因 × 12 个样本', 'ok')
    return true
  } catch (error) {
    notify(error.message)
    return false
  } finally {
    state.busy = null
  }
}

export async function loadMatrix(text, name = 'uploaded.csv') {
  if (state.busy) return false
  state.busy = 'dataset'
  try {
    const dataset = await api.dataset(text, name)
    applyDataset(dataset, name)
    const report = dataset.report || {}
    notify(`已载入 ${report.gene_count} 个基因 × ${report.sample_count} 个样本`, 'ok')
    return true
  } catch (error) {
    notify(error.message)
    return false
  } finally {
    state.busy = null
  }
}

export async function runDiff() {
  if (!state.dataset) {
    notify('请先载入表达矩阵')
    return false
  }
  if (!state.params.control || !state.params.treatment) {
    notify('请选择对照组与处理组')
    return false
  }
  if (state.params.control === state.params.treatment) {
    notify('对照组与处理组不能相同')
    return false
  }
  state.busy = 'diff'
  try {
    const params = snapshotParams()
    const result = await api.diffexp({
      dataset: state.dataset,
      control: params.control,
      treatment: params.treatment,
      log2fc: params.log2fc,
      qvalue: params.qvalue,
    })
    state.diff = result
    state.appliedParams = params
    state.patterns = null
    state.enrich = null
    notify(`差异分析完成：${result.summary.up} 个上调，${result.summary.down} 个下调`, 'ok')
    return true
  } catch (error) {
    notify(error.message)
    return false
  } finally {
    state.busy = null
  }
}

export async function runPatterns(force = false) {
  if (!state.dataset || !state.diff) {
    notify('请先完成差异分析')
    return false
  }
  if (state.patterns && !force) return true
  state.busy = 'patterns'
  try {
    const genes = state.diff.genes.slice(0, 40).map((item) => item.gene)
    const result = await api.patterns({ dataset: state.dataset, genes })
    state.patterns = result
    return true
  } catch (error) {
    notify(error.message)
    return false
  } finally {
    state.busy = null
  }
}

function genesForSet() {
  const genes = state.diff.genes
  if (state.enrichSet === 'up') {
    return genes.filter((item) => item.direction === 'up').map((item) => item.gene)
  }
  if (state.enrichSet === 'down') {
    return genes.filter((item) => item.direction === 'down').map((item) => item.gene)
  }
  return genes.filter((item) => item.direction !== 'ns').map((item) => item.gene)
}

export async function runEnrich(force = false) {
  if (!state.dataset || !state.diff) {
    notify('请先完成差异分析')
    return false
  }
  if (state.enrich && !force) return true
  const genes = genesForSet()
  if (!genes.length) {
    notify('当前基因集为空，请调整筛选阈值或切换基因集')
    return false
  }
  state.busy = 'enrich'
  try {
    const result = await api.enrich({
      dataset: state.dataset,
      genes,
      database: state.enrichDb,
    })
    state.enrich = result
    return true
  } catch (error) {
    notify(error.message)
    return false
  } finally {
    state.busy = null
  }
}

export async function setEnrichDb(database) {
  if (state.enrichDb === database) return
  state.enrichDb = database
  if (state.diff) await runEnrich(true)
}

export async function setEnrichSet(set) {
  if (state.enrichSet === set) return
  state.enrichSet = set
  if (state.diff) await runEnrich(true)
}
