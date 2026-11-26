<script setup>
import { computed, ref } from 'vue'
import { fmtP, truncate } from '../utils'

const props = defineProps({
  terms: { type: Array, default: () => [] },
})

const W = 520
const labelW = 148
const rightW = 46
const top = 8
const rowH = 30
const bottom = 34
const barArea = W - labelW - rightW

const maxValue = computed(() =>
  Math.max(3, ...props.terms.map((term) => term.neg_log10_q || 0)) * 1.08
)

const height = computed(() => top + props.terms.length * rowH + bottom)

const bars = computed(() =>
  props.terms.map((term, index) => {
    const value = Math.max(0, term.neg_log10_q || 0)
    return {
      ...term,
      index,
      y: top + index * rowH,
      width: (value / maxValue.value) * barArea,
      value,
    }
  })
)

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

const ticks = computed(() => [0, maxValue.value / 2, maxValue.value])
</script>

<template>
  <div ref="wrap" class="chart-wrap enrich-bar" @mouseleave="onLeave">
    <svg :viewBox="`0 0 ${W} ${height}`" :style="{ height: `${height}px` }" role="img" aria-label="富集条形图">
      <defs>
        <linearGradient id="enrich-bar-gradient" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0%" stop-color="#8b5cf6" />
          <stop offset="100%" stop-color="#2dd4bf" />
        </linearGradient>
      </defs>

      <g class="grid">
        <line
          v-for="tick in ticks"
          :key="`g-${tick}`"
          :x1="labelW + (tick / maxValue) * barArea"
          :x2="labelW + (tick / maxValue) * barArea"
          :y1="top"
          :y2="height - bottom"
        />
      </g>

      <g class="rows">
        <g
          v-for="item in bars"
          :key="item.id"
          @mousemove="onMove($event, item)"
          @mouseenter="hovered = item"
        >
          <rect
            :x="0"
            :y="item.y + 2"
            :width="W"
            :height="rowH - 4"
            rx="6"
            :fill="hovered && hovered.id === item.id ? 'rgba(148,163,184,0.07)' : 'transparent'"
          />
          <text
            :x="labelW - 10"
            :y="item.y + rowH / 2 + 3.5"
            text-anchor="end"
            class="term-label"
          >
            {{ truncate(item.name_zh, 15) }}
          </text>
          <rect
            :x="labelW"
            :y="item.y + rowH / 2 - 5"
            :width="barArea"
            height="10"
            rx="5"
            fill="rgba(148,163,184,0.08)"
          />
          <rect
            :x="labelW"
            :y="item.y + rowH / 2 - 5"
            :width="Math.max(3, item.width)"
            height="10"
            rx="5"
            fill="url(#enrich-bar-gradient)"
          />
          <text
            :x="labelW + item.width + 8"
            :y="item.y + rowH / 2 + 3.5"
            class="value-label"
          >
            {{ item.value.toFixed(1) }}
          </text>
        </g>
      </g>

      <g class="axis">
        <line :x1="labelW" :x2="labelW + barArea" :y1="height - bottom" :y2="height - bottom" />
        <text
          v-for="tick in ticks"
          :key="`t-${tick}`"
          :x="labelW + (tick / maxValue) * barArea"
          :y="height - bottom + 16"
          text-anchor="middle"
          class="tick"
        >
          {{ tick.toFixed(0) }}
        </text>
        <text :x="labelW + barArea / 2" :y="height - 6" text-anchor="middle" class="axis-title">
          −log10(q)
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
.enrich-bar {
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

.value-label {
  font-family: var(--mono);
  font-size: 9px;
  fill: #7e8ba1;
}

.tick {
  font-family: var(--mono);
  font-size: 9px;
  fill: #6f7c93;
}

.axis line {
  stroke: rgba(148, 163, 184, 0.22);
}

.axis-title {
  font-family: var(--mono);
  font-size: 9px;
  fill: #77839a;
  letter-spacing: 0.04em;
}
</style>
