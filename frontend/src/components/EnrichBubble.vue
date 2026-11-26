<script setup>
import { computed, ref } from 'vue'
import { fmtP, mixColor, truncate } from '../utils'

const props = defineProps({
  terms: { type: Array, default: () => [] },
})

const W = 560
const labelW = 148
const right = 26
const top = 12
const rowH = 30
const bottom = 46
const plotWidth = W - labelW - right

const maxFold = computed(() =>
  Math.max(2, ...props.terms.map((term) => term.fold || 0)) * 1.16
)
const maxCount = computed(() => Math.max(3, ...props.terms.map((term) => term.count || 0)))
const qRange = computed(() => {
  const values = props.terms.map((term) => term.neg_log10_q || 0)
  return { min: Math.min(...values, 0), max: Math.max(...values, 1) }
})

const height = computed(() => top + props.terms.length * rowH + bottom)

function bx(fold) {
  return labelW + (Math.max(0, fold) / maxFold.value) * plotWidth
}

function bubbleColor(value) {
  const { min, max } = qRange.value
  const t = max === min ? 1 : (value - min) / (max - min)
  if (t < 0.5) return mixColor('#60a5fa', '#a78bfa', t * 2)
  return mixColor('#a78bfa', '#fbbf24', (t - 0.5) * 2)
}

const bubbles = computed(() =>
  props.terms.map((term, index) => ({
    ...term,
    index,
    cx: bx(term.fold || 0),
    cy: top + index * rowH + rowH / 2,
    radius: 4.5 + 9 * Math.sqrt((term.count || 1) / maxCount.value),
    color: bubbleColor(term.neg_log10_q || 0),
  }))
)

const ticks = computed(() => Array.from({ length: 5 }, (_, index) => (maxFold.value / 4) * index))

const wrap = ref(null)
const hovered = ref(null)
const tip = ref({ x: 0, y: 0 })

function onMove(event, term) {
  const rect = wrap.value?.getBoundingClientRect()
  if (!rect) return
  hovered.value = term
  tip.value = { x: event.clientX - rect.left, y: event.clientY - rect.top }
}

function onLeave() {
  hovered.value = null
}
</script>

<template>
  <div ref="wrap" class="chart-wrap enrich-bubble" @mouseleave="onLeave">
    <svg :viewBox="`0 0 ${W} ${height}`" :style="{ height: `${height}px` }" role="img" aria-label="富集气泡图">
      <g class="grid">
        <line
          v-for="tick in ticks"
          :key="`g-${tick}`"
          :x1="bx(tick)"
          :x2="bx(tick)"
          :y1="top"
          :y2="height - bottom"
        />
      </g>

      <g class="rows">
        <g
          v-for="item in bubbles"
          :key="item.id"
          @mousemove="onMove($event, item)"
          @mouseenter="hovered = item"
        >
          <rect
            :x="0"
            :y="item.cy - rowH / 2 + 2"
            :width="W"
            :height="rowH - 4"
            rx="6"
            :fill="hovered && hovered.id === item.id ? 'rgba(148,163,184,0.07)' : 'transparent'"
          />
          <text
            :x="labelW - 12"
            :y="item.cy + 3.5"
            text-anchor="end"
            class="term-label"
          >
            {{ truncate(item.name_zh, 15) }}
          </text>
          <circle
            :cx="item.cx"
            :cy="item.cy"
            :r="hovered && hovered.id === item.id ? item.radius + 1.6 : item.radius"
            :fill="item.color"
            fill-opacity="0.82"
            :stroke="hovered && hovered.id === item.id ? '#fff' : 'rgba(255,255,255,0.28)'"
            stroke-width="1"
          />
        </g>
      </g>

      <g class="axis">
        <line :x1="labelW" :x2="labelW + plotWidth" :y1="height - bottom" :y2="height - bottom" />
        <line :x1="bx(1)" :x2="bx(1)" :y1="top" :y2="height - bottom" stroke-dasharray="3 5" class="reference" />
        <text :x="bx(1) + 5" :y="height - bottom - 6" class="reference-label">fold = 1</text>
        <text
          v-for="tick in ticks"
          :key="`t-${tick}`"
          :x="bx(tick)"
          :y="height - bottom + 16"
          text-anchor="middle"
          class="tick"
        >
          {{ tick.toFixed(1) }}
        </text>
        <text :x="labelW + plotWidth / 2" :y="height - 8" text-anchor="middle" class="axis-title">
          Fold enrichment
        </text>
      </g>
    </svg>

    <div v-if="hovered" class="chart-tip" :style="{ left: `${tip.x}px`, top: `${tip.y}px` }">
      <div class="tip-title">{{ hovered.name_zh }}</div>
      <div class="tip-row"><span>条目</span><b>{{ hovered.id }}</b></div>
      <div class="tip-row"><span>命中 / 背景</span><b>{{ hovered.count }} / {{ hovered.term_size }}</b></div>
      <div class="tip-row"><span>Fold</span><b>{{ hovered.fold.toFixed(2) }}</b></div>
      <div class="tip-row"><span>q 值</span><b>{{ fmtP(hovered.q) }}</b></div>
    </div>
  </div>
</template>

<style scoped>
.enrich-bubble {
  position: relative;
}

svg {
  width: 100%;
  height: auto;
  display: block;
  overflow: visible;
}

.grid line {
  stroke: rgba(148, 163, 184, 0.07);
}

.term-label {
  font-size: 10px;
  fill: #b3bfd2;
  font-family: var(--sans);
}

.axis line {
  stroke: rgba(148, 163, 184, 0.22);
}

.reference {
  stroke: rgba(148, 163, 184, 0.3);
}

.reference-label {
  font-family: var(--mono);
  font-size: 8.5px;
  fill: #5f6a7f;
}

.tick {
  font-family: var(--mono);
  font-size: 9px;
  fill: #6f7c93;
}

.axis-title {
  font-family: var(--mono);
  font-size: 9px;
  fill: #77839a;
  letter-spacing: 0.04em;
}
</style>
