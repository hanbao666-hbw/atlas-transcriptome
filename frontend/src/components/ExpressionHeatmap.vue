<script setup>
import { computed, ref } from 'vue'
import { fmtSigned, groupColor, heatColor } from '../utils'

const props = defineProps({
  genes: { type: Array, default: () => [] },
  samples: { type: Array, default: () => [] },
  groups: { type: Array, default: () => [] },
  z: { type: Array, default: () => [] },
  raw: { type: Array, default: () => [] },
})

const W = 940
const labelW = 104
const top = 78
const cellH = 14
const gap = 1

const groupNames = computed(() => [...new Set(props.groups)])
const rowCount = computed(() => props.genes.length)
const columnCount = computed(() => props.samples.length)

const plotWidth = computed(() => W - labelW - 14)
const cellW = computed(() => plotWidth.value / Math.max(1, columnCount.value))
const height = computed(() => top + rowCount.value * (cellH + gap) + 16)

const rows = computed(() =>
  props.genes.map((gene, rowIndex) => ({
    gene,
    y: top + rowIndex * (cellH + gap),
    cells: props.samples.map((sample, columnIndex) => ({
      key: `${gene}-${sample}`,
      x: labelW + columnIndex * cellW.value + 0.6,
      width: Math.max(1.2, cellW.value - 1.4),
      value: props.z[rowIndex]?.[columnIndex] ?? 0,
      raw: props.raw[rowIndex]?.[columnIndex],
      sample,
      columnIndex,
    })),
  }))
)

const columnMeta = computed(() =>
  props.samples.map((sample, index) => ({
    sample,
    group: props.groups[index] || 'Group',
    color: groupColor(props.groups[index] || 'Group', groupNames.value),
    x: labelW + index * cellW.value + cellW.value / 2,
  }))
)

const wrap = ref(null)
const hovered = ref(null)
const tip = ref({ x: 0, y: 0 })

function onMove(event) {
  const rect = wrap.value?.getBoundingClientRect()
  if (!rect) return
  const scale = rect.width / W
  const mx = (event.clientX - rect.left) / scale
  const my = (event.clientY - rect.top) / scale

  if (mx < labelW || my < top) {
    hovered.value = null
    return
  }
  const columnIndex = Math.floor((mx - labelW) / cellW.value)
  const rowIndex = Math.floor((my - top) / (cellH + gap))
  if (
    columnIndex < 0 ||
    columnIndex >= columnCount.value ||
    rowIndex < 0 ||
    rowIndex >= rowCount.value
  ) {
    hovered.value = null
    return
  }
  hovered.value = {
    gene: props.genes[rowIndex],
    sample: props.samples[columnIndex],
    group: props.groups[columnIndex],
    z: props.z[rowIndex]?.[columnIndex] ?? 0,
    raw: props.raw[rowIndex]?.[columnIndex],
    rowIndex,
    columnIndex,
  }
  tip.value = { x: event.clientX - rect.left, y: event.clientY - rect.top }
}

function onLeave() {
  hovered.value = null
}
</script>

<template>
  <div ref="wrap" class="chart-wrap heatmap-wrap" @mousemove="onMove" @mouseleave="onLeave">
    <svg :viewBox="`0 0 ${W} ${height}`" :style="{ height: `${height}px` }" role="img" aria-label="差异基因表达热图">
      <g class="column-labels">
        <text
          v-for="meta in columnMeta"
          :key="meta.sample"
          :x="meta.x"
          :y="top - 16"
          :transform="`rotate(-38 ${meta.x} ${top - 16})`"
          text-anchor="start"
          class="sample-label"
        >
          {{ meta.sample }}
        </text>
      </g>

      <g class="group-strip">
        <rect
          v-for="meta in columnMeta"
          :key="`g-${meta.sample}`"
          :x="meta.x - cellW / 2 + 1"
          :y="top - 8"
          :width="Math.max(2, cellW - 2)"
          height="3"
          rx="1.5"
          :fill="meta.color"
          opacity="0.7"
        />
      </g>

      <g class="row-labels">
        <text
          v-for="(row, index) in rows"
          :key="`label-${row.gene}`"
          :x="labelW - 10"
          :y="row.y + cellH / 2 + 3"
          text-anchor="end"
          class="gene-label"
          :class="{ dim: hovered && hovered.rowIndex !== index }"
        >
          {{ row.gene }}
        </text>
      </g>

      <g class="cells">
        <g v-for="(row, rowIndex) in rows" :key="`row-${row.gene}`">
          <rect
            v-for="cell in row.cells"
            :key="cell.key"
            :x="cell.x"
            :y="row.y"
            :width="cell.width"
            :height="cellH"
            rx="2.4"
            :fill="heatColor(cell.value)"
            :stroke="hovered && hovered.rowIndex === rowIndex && hovered.columnIndex === cell.columnIndex ? 'rgba(255,255,255,0.85)' : 'transparent'"
            stroke-width="1"
          />
        </g>
      </g>
    </svg>

    <div v-if="hovered" class="chart-tip" :style="{ left: `${tip.x}px`, top: `${tip.y}px` }">
      <div class="tip-title">{{ hovered.gene }}</div>
      <div class="tip-row"><span>样本</span><b>{{ hovered.sample }}</b></div>
      <div class="tip-row"><span>z-score</span><b>{{ fmtSigned(hovered.z, 2) }}</b></div>
      <div class="tip-row" v-if="hovered.raw !== undefined"><span>表达量</span><b>{{ hovered.raw?.toFixed(2) }}</b></div>
      <div class="tip-sub">{{ hovered.group }}</div>
    </div>
  </div>
</template>

<style scoped>
.heatmap-wrap {
  position: relative;
  max-height: 660px;
  overflow-y: auto;
  overflow-x: hidden;
}

svg {
  width: 100%;
  height: auto;
  display: block;
}

.sample-label {
  font-family: var(--mono);
  font-size: 9px;
  fill: #8794a9;
  letter-spacing: 0.02em;
}

.gene-label {
  font-family: var(--mono);
  font-size: 9.2px;
  fill: #9daabd;
  transition: fill 0.15s ease;
}

.gene-label.dim {
  fill: #5d687c;
}

.cells rect {
  transition: stroke 0.1s ease;
}

.cells rect:hover {
  stroke: rgba(255, 255, 255, 0.7);
}
</style>
