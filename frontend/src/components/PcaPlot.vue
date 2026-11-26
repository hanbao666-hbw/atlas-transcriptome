<script setup>
import { computed, ref } from 'vue'
import { fmtSigned, groupColor } from '../utils'

const props = defineProps({
  points: { type: Array, default: () => [] },
  explained: { type: Array, default: () => [0, 0] },
})

const W = 560
const H = 430
const PAD = { left: 58, right: 26, top: 26, bottom: 52 }

const groups = computed(() => [...new Set(props.points.map((point) => point.group))])

const domain = computed(() => {
  const xs = props.points.map((point) => point.x)
  const ys = props.points.map((point) => point.y)
  const xMin = Math.min(0, ...xs)
  const xMax = Math.max(0, ...xs)
  const yMin = Math.min(0, ...ys)
  const yMax = Math.max(0, ...ys)
  const xPad = Math.max((xMax - xMin) * 0.16, 0.6)
  const yPad = Math.max((yMax - yMin) * 0.16, 0.6)
  return {
    xMin: xMin - xPad,
    xMax: xMax + xPad,
    yMin: yMin - yPad,
    yMax: yMax + yPad,
  }
})

function sx(value) {
  const { xMin, xMax } = domain.value
  return PAD.left + ((value - xMin) / (xMax - xMin)) * (W - PAD.left - PAD.right)
}

function sy(value) {
  const { yMin, yMax } = domain.value
  return PAD.top + (1 - (value - yMin) / (yMax - yMin)) * (H - PAD.top - PAD.bottom)
}

const xTicks = computed(() => {
  const { xMin, xMax } = domain.value
  return Array.from({ length: 5 }, (_, index) => xMin + ((xMax - xMin) / 4) * index)
})

const yTicks = computed(() => {
  const { yMin, yMax } = domain.value
  return Array.from({ length: 5 }, (_, index) => yMin + ((yMax - yMin) / 4) * index)
})

function hull(points) {
  if (points.length < 3) return points
  const sorted = [...points].sort((a, b) => a.px - b.px || a.py - b.py)
  const cross = (o, a, b) => (a.px - o.px) * (b.py - o.py) - (a.py - o.py) * (b.px - o.px)
  const lower = []
  for (const point of sorted) {
    while (lower.length >= 2 && cross(lower[lower.length - 2], lower[lower.length - 1], point) <= 0) lower.pop()
    lower.push(point)
  }
  const upper = []
  for (let index = sorted.length - 1; index >= 0; index -= 1) {
    const point = sorted[index]
    while (upper.length >= 2 && cross(upper[upper.length - 2], upper[upper.length - 1], point) <= 0) upper.pop()
    upper.push(point)
  }
  upper.pop()
  lower.pop()
  return lower.concat(upper)
}

const groupShapes = computed(() =>
  groups.value.map((name) => {
    const members = props.points
      .filter((point) => point.group === name)
      .map((point) => ({ ...point, px: sx(point.x), py: sy(point.y) }))
    return {
      name,
      color: groupColor(name, groups.value),
      points: members,
      hull: hull(members)
        .map((point) => `${point.px.toFixed(2)},${point.py.toFixed(2)}`)
        .join(' '),
      centroid: members.length
        ? {
            x: members.reduce((sum, point) => sum + point.px, 0) / members.length,
            y: members.reduce((sum, point) => sum + point.py, 0) / members.length,
          }
        : null,
    }
  })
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
  let best = null
  let bestDistance = 18
  props.points.forEach((point) => {
    const distance = Math.hypot(sx(point.x) - mx, sy(point.y) - my)
    if (distance < bestDistance) {
      bestDistance = distance
      best = point
    }
  })
  hovered.value = best
  tip.value = { x: event.clientX - rect.left, y: event.clientY - rect.top }
}

function onLeave() {
  hovered.value = null
}

function fmtTick(value) {
  return Math.abs(value) < 0.05 ? '0' : value.toFixed(1)
}
</script>

<template>
  <div ref="wrap" class="chart-wrap pca" @mousemove="onMove" @mouseleave="onLeave">
    <svg :viewBox="`0 0 ${W} ${H}`" role="img" aria-label="样本 PCA 散点图">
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

      <g class="zero-lines">
        <line :x1="sx(0)" :x2="sx(0)" :y1="PAD.top" :y2="H - PAD.bottom" />
        <line :x1="PAD.left" :x2="W - PAD.right" :y1="sy(0)" :y2="sy(0)" />
      </g>

      <g v-for="shape in groupShapes" :key="shape.name">
        <polygon
          v-if="shape.hull"
          :points="shape.hull"
          :fill="shape.color"
          fill-opacity="0.06"
          :stroke="shape.color"
          stroke-opacity="0.24"
          stroke-width="1"
          stroke-linejoin="round"
        />
        <text
          v-if="shape.centroid"
          :x="shape.centroid.x"
          :y="shape.centroid.y - 14"
          text-anchor="middle"
          class="centroid-label"
          :fill="shape.color"
        >
          {{ shape.name }}
        </text>
      </g>

      <g class="samples">
        <g v-for="point in points" :key="point.name">
          <circle
            :cx="sx(point.x)"
            :cy="sy(point.y)"
            :r="hovered && hovered.name === point.name ? 7 : 5.4"
            :fill="groupColor(point.group, groups)"
            :stroke="hovered && hovered.name === point.name ? '#fff' : 'rgba(255,255,255,0.35)'"
            stroke-width="1.2"
          />
          <text :x="sx(point.x) + 9" :y="sy(point.y) + 3.5" class="sample-label">
            {{ point.name }}
          </text>
        </g>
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
          {{ fmtTick(tick) }}
        </text>
        <text
          v-for="tick in yTicks"
          :key="`yt-${tick}`"
          :x="PAD.left - 10"
          :y="sy(tick) + 3"
          text-anchor="end"
          class="tick"
        >
          {{ fmtTick(tick) }}
        </text>
        <text :x="PAD.left + (W - PAD.left - PAD.right) / 2" :y="H - 10" text-anchor="middle" class="axis-title">
          PC1 · {{ explained[0]?.toFixed(1) }}%
        </text>
        <text x="16" y="215" text-anchor="middle" class="axis-title" transform="rotate(-90 16 215)">
          PC2 · {{ explained[1]?.toFixed(1) }}%
        </text>
      </g>
    </svg>

    <div v-if="hovered" class="chart-tip" :style="{ left: `${tip.x}px`, top: `${tip.y}px` }">
      <div class="tip-title">{{ hovered.name }}</div>
      <div class="tip-row"><span>分组</span><b>{{ hovered.group }}</b></div>
      <div class="tip-row"><span>PC1</span><b>{{ fmtSigned(hovered.x, 2) }}</b></div>
      <div class="tip-row"><span>PC2</span><b>{{ fmtSigned(hovered.y, 2) }}</b></div>
    </div>

    <div class="legend">
      <span v-for="name in groups" :key="name" class="legend-item">
        <i class="legend-swatch" :style="{ background: groupColor(name, groups) }"></i>{{ name }}
      </span>
      <span class="legend-hint">PC1 + PC2 解释 {{ (explained[0] + explained[1]).toFixed(1) }}% 方差</span>
    </div>
  </div>
</template>

<style scoped>
.pca {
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
}

.zero-lines line {
  stroke: rgba(148, 163, 184, 0.22);
  stroke-dasharray: 3 5;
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
  letter-spacing: 0.06em;
  fill: #77839a;
}

.sample-label {
  font-family: var(--mono);
  font-size: 8.6px;
  fill: #8b98ad;
}

.centroid-label {
  font-family: var(--mono);
  font-size: 9px;
  letter-spacing: 0.16em;
  text-transform: uppercase;
  opacity: 0.8;
}

.legend {
  display: flex;
  align-items: center;
  gap: 14px;
  flex-wrap: wrap;
  padding: 10px 4px 0;
}

.legend-hint {
  margin-left: auto;
  font-family: var(--mono);
  font-size: 9.5px;
  color: #5f6a7f;
}
</style>
