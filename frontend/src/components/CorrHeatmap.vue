<script setup>
import { computed, ref } from 'vue'
import { corrColor, groupColor } from '../utils'

const props = defineProps({
  samples: { type: Array, default: () => [] },
  groups: { type: Array, default: () => [] },
  values: { type: Array, default: () => [] },
})

const W = 640
const left = 86
const top = 78
const right = 14

const count = computed(() => props.samples.length)
const cell = computed(() => (W - left - right) / Math.max(1, count.value))
const height = computed(() => top + count.value * cell.value + 16)
const groupNames = computed(() => [...new Set(props.groups)])

const cells = computed(() => {
  const list = []
  for (let row = 0; row < count.value; row += 1) {
    for (let column = 0; column < count.value; column += 1) {
      const value = props.values[row]?.[column] ?? 0
      list.push({
        key: `${row}-${column}`,
        x: left + column * cell.value + 0.6,
        y: top + row * cell.value + 0.6,
        size: Math.max(1, cell.value - 1.2),
        value,
        row,
        column,
      })
    }
  }
  return list
})

const labels = computed(() =>
  props.samples.map((sample, index) => ({
    sample,
    index,
    group: props.groups[index] || 'Group',
    color: groupColor(props.groups[index] || 'Group', groupNames.value),
    x: left + index * cell.value + cell.value / 2,
    y: top + index * cell.value + cell.value / 2,
  }))
)

const showValues = computed(() => cell.value >= 34)

const wrap = ref(null)
const hovered = ref(null)
const tip = ref({ x: 0, y: 0 })

function onMove(event) {
  const rect = wrap.value?.getBoundingClientRect()
  if (!rect) return
  const scale = rect.width / W
  const mx = (event.clientX - rect.left) / scale
  const my = (event.clientY - rect.top) / scale
  const column = Math.floor((mx - left) / cell.value)
  const row = Math.floor((my - top) / cell.value)
  if (row < 0 || column < 0 || row >= count.value || column >= count.value) {
    hovered.value = null
    return
  }
  hovered.value = {
    row,
    column,
    value: props.values[row]?.[column] ?? 0,
  }
  tip.value = { x: event.clientX - rect.left, y: event.clientY - rect.top }
}

function onLeave() {
  hovered.value = null
}
</script>

<template>
  <div ref="wrap" class="chart-wrap corr-wrap" @mousemove="onMove" @mouseleave="onLeave">
    <svg :viewBox="`0 0 ${W} ${height}`" :style="{ height: `${height}px` }" role="img" aria-label="样本相关性热图">
      <g class="column-labels">
        <text
          v-for="meta in labels"
          :key="`c-${meta.sample}`"
          :x="meta.x"
          :y="top - 18"
          :transform="`rotate(-38 ${meta.x} ${top - 18})`"
          text-anchor="start"
          class="sample-label"
        >
          {{ meta.sample }}
        </text>
      </g>

      <g class="group-strip">
        <rect
          v-for="meta in labels"
          :key="`b-${meta.sample}`"
          :x="meta.x - cell / 2 + 1"
          :y="top - 8"
          :width="Math.max(2, cell - 2)"
          height="3"
          rx="1.5"
          :fill="meta.color"
          opacity="0.7"
        />
      </g>

      <g class="row-labels">
        <text
          v-for="meta in labels"
          :key="`r-${meta.sample}`"
          :x="left - 10"
          :y="meta.y + 3.5"
          text-anchor="end"
          class="sample-label"
          :class="{ dim: hovered && hovered.row !== meta.index }"
        >
          {{ meta.sample }}
        </text>
      </g>

      <g class="cells">
        <rect
          v-for="item in cells"
          :key="item.key"
          :x="item.x"
          :y="item.y"
          :width="item.size"
          :height="item.size"
          rx="3"
          :fill="corrColor(item.value)"
          :stroke="hovered && hovered.row === item.row && hovered.column === item.column ? 'rgba(255,255,255,0.85)' : 'transparent'"
          stroke-width="1"
        />
        <text
          v-for="item in cells"
          v-show="showValues"
          :key="`t-${item.key}`"
          :x="item.x + item.size / 2"
          :y="item.y + item.size / 2 + 3"
          text-anchor="middle"
          class="cell-value"
        >
          {{ item.value.toFixed(2) }}
        </text>
      </g>
    </svg>

    <div v-if="hovered" class="chart-tip" :style="{ left: `${tip.x}px`, top: `${tip.y}px` }">
      <div class="tip-title">{{ samples[hovered.row] }} × {{ samples[hovered.column] }}</div>
      <div class="tip-row"><span>Pearson r</span><b>{{ hovered.value.toFixed(4) }}</b></div>
      <div class="tip-sub">{{ groups[hovered.row] }} · {{ groups[hovered.column] }}</div>
    </div>

    <div class="legend">
      <span class="legend-item"><i class="legend-swatch" style="background: #131a27"></i>低相关</span>
      <span class="legend-item"><i class="legend-swatch" style="background: #2dd4bf"></i>高相关</span>
    </div>
  </div>
</template>

<style scoped>
.corr-wrap {
  position: relative;
}

svg {
  width: 100%;
  height: auto;
  display: block;
}

.sample-label {
  font-family: var(--mono);
  font-size: 8.6px;
  fill: #8b98ad;
}

.sample-label.dim {
  fill: #5d687c;
}

.cell-value {
  font-family: var(--mono);
  font-size: 7.6px;
  fill: rgba(233, 238, 247, 0.62);
  pointer-events: none;
}

.legend {
  display: flex;
  gap: 14px;
  padding: 10px 4px 0;
}
</style>
