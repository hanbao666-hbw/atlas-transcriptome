<script setup>
import { computed } from 'vue'
import { groupColor } from '../utils'

const props = defineProps({
  values: { type: Array, default: () => [] },
  sampleGroups: { type: Array, default: () => [] },
  samples: { type: Array, default: () => [] },
  groupNames: { type: Array, default: () => [] },
  gene: { type: String, default: '' },
})

const W = 264
const H = 124
const PAD = { left: 10, right: 10, top: 14, bottom: 20 }

const domain = computed(() => {
  const min = Math.min(...props.values)
  const max = Math.max(...props.values)
  const pad = Math.max((max - min) * 0.18, 0.25)
  return { min: min - pad, max: max + pad }
})

function px(index) {
  const count = Math.max(1, props.values.length - 1)
  return PAD.left + (index / count) * (W - PAD.left - PAD.right)
}

function py(value) {
  const { min, max } = domain.value
  return PAD.top + (1 - (value - min) / (max - min)) * (H - PAD.top - PAD.bottom)
}

const points = computed(() =>
  props.values.map((value, index) => ({
    value,
    x: px(index),
    y: py(value),
    group: props.sampleGroups[index] || 'Group',
    sample: props.samples[index] || '',
  }))
)

const path = computed(() => points.value.map((point, index) => `${index === 0 ? 'M' : 'L'}${point.x.toFixed(2)} ${point.y.toFixed(2)}`).join(' '))

const bands = computed(() => {
  const list = []
  let start = 0
  for (let index = 1; index <= points.value.length; index += 1) {
    const current = points.value[index]
    const previous = points.value[index - 1]
    if (!current || current.group !== previous.group) {
      list.push({
        key: `${previous.group}-${start}`,
        group: previous.group,
        x: px(start) - 4,
        width: px(index - 1) - px(start) + 8,
        color: groupColor(previous.group, props.groupNames),
      })
      start = index
    }
  }
  return list
})

const groupMeans = computed(() => {
  const buckets = {}
  points.value.forEach((point) => {
    if (!buckets[point.group]) buckets[point.group] = []
    buckets[point.group].push(point)
  })
  return Object.entries(buckets).map(([group, items]) => {
    const mean = items.reduce((sum, item) => sum + item.value, 0) / items.length
    return {
      group,
      y: py(mean),
      x1: Math.min(...items.map((item) => item.x)),
      x2: Math.max(...items.map((item) => item.x)),
      color: groupColor(group, props.groupNames),
      mean,
    }
  })
})
</script>

<template>
  <div class="profile">
    <svg :viewBox="`0 0 ${W} ${H}`" role="img" :aria-label="`${gene} 表达轮廓`">
      <g class="bands">
        <rect
          v-for="band in bands"
          :key="band.key"
          :x="band.x"
          :y="PAD.top - 6"
          :width="band.width"
          :height="H - PAD.top - PAD.bottom + 12"
          rx="5"
          :fill="band.color"
          opacity="0.06"
        />
      </g>

      <g class="means">
        <line
          v-for="mean in groupMeans"
          :key="mean.group"
          :x1="mean.x1"
          :x2="mean.x2"
          :y1="mean.y"
          :y2="mean.y"
          :stroke="mean.color"
          stroke-width="1.4"
          stroke-dasharray="4 4"
          opacity="0.75"
        />
      </g>

      <path :d="path" fill="none" stroke="rgba(167,139,250,0.6)" stroke-width="1.4" stroke-linejoin="round" />

      <g class="dots">
        <circle
          v-for="(point, index) in points"
          :key="index"
          :cx="point.x"
          :cy="point.y"
          r="2.6"
          :fill="groupColor(point.group, groupNames)"
        >
          <title>{{ point.sample }} · {{ point.group }} · {{ point.value.toFixed(2) }}</title>
        </circle>
      </g>

      <g class="axis-labels">
        <text x="PAD.left" :y="H - 6" class="tick">{{ samples[0] }}</text>
        <text :x="W - PAD.right" :y="H - 6" text-anchor="end" class="tick">
          {{ samples[samples.length - 1] }}
        </text>
        <text x="PAD.left" :y="PAD.top - 3" class="tick">{{ domain.max.toFixed(1) }}</text>
        <text x="PAD.left" :y="H - PAD.bottom + 9" class="tick">{{ domain.min.toFixed(1) }}</text>
      </g>
    </svg>
  </div>
</template>

<style scoped>
.profile svg {
  width: 100%;
  height: auto;
  display: block;
  overflow: visible;
}

.tick {
  font-family: var(--mono);
  font-size: 7.6px;
  fill: #667287;
}
</style>
