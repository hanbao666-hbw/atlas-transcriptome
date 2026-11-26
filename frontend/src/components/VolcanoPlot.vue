<script setup>
import { computed, ref } from 'vue'
import { fmtP, fmtSigned } from '../utils'

const props = defineProps({
  genes: { type: Array, default: () => [] },
  fcThreshold: { type: Number, default: 1 },
  qThreshold: { type: Number, default: 0.05 },
})

const W = 860
const H = 440
const PAD = { left: 58, right: 28, top: 24, bottom: 50 }
const plotW = W - PAD.left - PAD.right
const plotH = H - PAD.top - PAD.bottom

const prepared = computed(() =>
  props.genes.map((item) => ({
    ...item,
    px: item.log2fc,
    py: -Math.log10(Math.max(item.q, 1e-300)),
  }))
)

const xMax = computed(() => {
  const max = Math.max(
    props.fcThreshold * 1.8,
    2,
    ...prepared.value.map((item) => Math.abs(item.px))
  )
  return Math.ceil(max * 1.1 * 10) / 10
})

const yMax = computed(() => {
  const raw = Math.max(
    4,
    -Math.log10(Math.max(props.qThreshold, 1e-300)) + 1.2,
    ...prepared.value.map((item) => item.py)
  )
  return Math.min(12, Math.ceil(raw * 1.05))
})

function sx(value) {
  return PAD.left + ((value + xMax.value) / (2 * xMax.value)) * plotW
}

function sy(value) {
  return PAD.top + (1 - Math.min(value, yMax.value) / yMax.value) * plotH
}

const xTicks = computed(() => [
  -xMax.value,
  -xMax.value / 2,
  0,
  xMax.value / 2,
  xMax.value,
])

const yTicks = computed(() => Array.from({ length: 6 }, (_, index) => (yMax.value / 5) * index))

const backgroundPoints = computed(() => prepared.value.filter((item) => item.direction === 'ns'))
const signalPoints = computed(() => prepared.value.filter((item) => item.direction !== 'ns'))
const labeled = computed(() =>
  [...signalPoints.value].sort((a, b) => a.q - b.q).slice(0, 7)
)

const counts = computed(() => {
  let up = 0
  let down = 0
  prepared.value.forEach((item) => {
    if (item.direction === 'up') up += 1
    if (item.direction === 'down') down += 1
  })
  return { up, down, ns: prepared.value.length - up - down }
})

const wrap = ref(null)
const hovered = ref(null)
const tip = ref({ x: 0, y: 0 })

function onMove(event) {
  const rect = wrap.value?.getBoundingClientRect()
  if (!rect) return
  const scale = rect.width / W
  const mx = (event.clientX - rect.left) / scale
  const my = (event.clientY - rect.top) / scale
  let best = null
  let bestDistance = 17
  prepared.value.forEach((item) => {
    const distance = Math.hypot(sx(item.px) - mx, sy(item.py) - my)
    if (distance < bestDistance) {
      bestDistance = distance
      best = item
    }
  })
  hovered.value = best
  tip.value = { x: event.clientX - rect.left, y: event.clientY - rect.top }
}

function onLeave() {
  hovered.value = null
}

function dotFill(item) {
  if (item.direction === 'up') return '#fb7185'
  if (item.direction === 'down') return '#60a5fa'
  return 'rgba(124, 140, 166, 0.5)'
}

function dotRadius(item) {
  return item.direction === 'ns' ? 2.5 : 3.7
}

function axisTick(value) {
  if (Math.abs(value) < 1e-9) return '0'
  return value.toFixed(1)
}
</script>

<template>
  <div ref="wrap" class="chart-wrap volcano" @mousemove="onMove" @mouseleave="onLeave">
    <svg :viewBox="`0 0 ${W} ${H}`" role="img" aria-label="火山图">
      <defs>
        <linearGradient id="volcano-bg" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="rgba(139,92,246,0.06)" />
          <stop offset="100%" stop-color="rgba(139,92,246,0)" />
        </linearGradient>
      </defs>

      <rect :x="PAD.left" :y="PAD.top" :width="plotW" :height="plotH" fill="url(#volcano-bg)" />

      <g class="grid">
        <line
          v-for="tick in yTicks"
          :key="`y${tick}`"
          :x1="PAD.left"
          :x2="W - PAD.right"
          :y1="sy(tick)"
          :y2="sy(tick)"
        />
        <line
          v-for="tick in xTicks"
          :key="`x${tick}`"
          :x1="sx(tick)"
          :x2="sx(tick)"
          :y1="PAD.top"
          :y2="H - PAD.bottom"
        />
      </g>

      <g class="thresholds">
        <line
          :x1="sx(-fcThreshold)"
          :x2="sx(-fcThreshold)"
          :y1="PAD.top"
          :y2="H - PAD.bottom"
          stroke="rgba(251,191,36,0.4)"
          stroke-dasharray="4 5"
        />
        <line
          :x1="sx(fcThreshold)"
          :x2="sx(fcThreshold)"
          :y1="PAD.top"
          :y2="H - PAD.bottom"
          stroke="rgba(251,191,36,0.4)"
          stroke-dasharray="4 5"
        />
        <line
          :x1="PAD.left"
          :x2="W - PAD.right"
          :y1="sy(-Math.log10(qThreshold))"
          :y2="sy(-Math.log10(qThreshold))"
          stroke="rgba(251,191,36,0.4)"
          stroke-dasharray="4 5"
        />
        <text
          :x="PAD.left + 8"
          :y="sy(-Math.log10(qThreshold)) - 7"
          class="threshold-label"
        >
          q = {{ qThreshold }}
        </text>
      </g>

      <g class="points">
        <circle
          v-for="item in backgroundPoints"
          :key="`n-${item.gene}`"
          :cx="sx(item.px)"
          :cy="sy(item.py)"
          :r="dotRadius(item)"
          :fill="dotFill(item)"
        />
        <circle
          v-for="item in signalPoints"
          :key="`s-${item.gene}`"
          :cx="sx(item.px)"
          :cy="sy(item.py)"
          :r="dotRadius(item)"
          :fill="dotFill(item)"
          :class="{ active: hovered && hovered.gene === item.gene }"
        />
      </g>

      <g class="labels">
        <text
          v-for="item in labeled"
          :key="`l-${item.gene}`"
          :x="sx(item.px) + 6"
          :y="sy(item.py) - 5"
          class="gene-label"
        >
          {{ item.gene }}
        </text>
      </g>

      <g class="axes">
        <line :x1="PAD.left" :x2="W - PAD.right" :y1="H - PAD.bottom" :y2="H - PAD.bottom" />
        <line :x1="PAD.left" :x2="PAD.left" :y1="PAD.top" :y2="H - PAD.bottom" />
        <text
          v-for="tick in xTicks"
          :key="`xt-${tick}`"
          :x="sx(tick)"
          :y="H - PAD.bottom + 18"
          text-anchor="middle"
          class="tick"
        >
          {{ axisTick(tick) }}
        </text>
        <text
          v-for="tick in yTicks"
          :key="`yt-${tick}`"
          :x="PAD.left - 10"
          :y="sy(tick) + 3"
          text-anchor="end"
          class="tick"
        >
          {{ tick.toFixed(1) }}
        </text>
        <text :x="PAD.left + plotW / 2" :y="H - 10" text-anchor="middle" class="axis-title">
          log2 fold change
        </text>
        <text x="16" y="220" text-anchor="middle" class="axis-title" transform="rotate(-90 16 220)">
          −log10(q)
        </text>
      </g>
    </svg>

    <div v-if="hovered" class="chart-tip" :style="{ left: `${tip.x}px`, top: `${tip.y}px` }">
      <div class="tip-title">{{ hovered.gene }}</div>
      <div class="tip-row"><span>log2FC</span><b>{{ fmtSigned(hovered.log2fc, 2) }}</b></div>
      <div class="tip-row"><span>q 值</span><b>{{ fmtP(hovered.q) }}</b></div>
      <div class="tip-row"><span>p 值</span><b>{{ fmtP(hovered.p) }}</b></div>
      <div class="tip-sub">{{ hovered.theme?.name_zh }}</div>
    </div>

    <div class="legend">
      <span class="legend-item"><i class="legend-swatch" style="background: #fb7185"></i>上调 · {{ counts.up }}</span>
      <span class="legend-item"><i class="legend-swatch" style="background: #60a5fa"></i>下调 · {{ counts.down }}</span>
      <span class="legend-item"><i class="legend-swatch" style="background: rgba(124,140,166,0.65)"></i>不显著 · {{ counts.ns }}</span>
      <span class="legend-hint">阈值线：|log2FC| ≥ {{ fcThreshold }} · q ≤ {{ qThreshold }}</span>
    </div>
  </div>
</template>

<style scoped>
.volcano {
  position: relative;
}

svg {
  width: 100%;
  height: auto;
  display: block;
  overflow: visible;
}

.grid line {
  stroke: rgba(148, 163, 184, 0.08);
  stroke-width: 1;
}

.threshold-label {
  font-family: var(--mono);
  font-size: 9px;
  fill: rgba(251, 191, 36, 0.75);
  letter-spacing: 0.04em;
}

.points circle {
  transition: r 0.12s ease, opacity 0.12s ease;
}

.points circle:hover,
.points circle.active {
  stroke: #fff;
  stroke-width: 1.2;
}

.axes line {
  stroke: rgba(148, 163, 184, 0.28);
}

.tick {
  font-family: var(--mono);
  font-size: 9.5px;
  fill: #6f7c93;
}

.axis-title {
  font-family: var(--mono);
  font-size: 9.5px;
  letter-spacing: 0.08em;
  fill: #77839a;
}

.gene-label {
  font-family: var(--mono);
  font-size: 9px;
  fill: #aab6ca;
}

.legend {
  display: flex;
  align-items: center;
  gap: 16px;
  flex-wrap: wrap;
  padding: 10px 4px 0;
}

.legend-hint {
  margin-left: auto;
  font-family: var(--mono);
  font-size: 9.5px;
  color: #5f6a7f;
  letter-spacing: 0.02em;
}
</style>
