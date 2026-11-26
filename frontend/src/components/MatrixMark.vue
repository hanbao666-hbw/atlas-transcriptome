<script setup>
import { computed } from 'vue'
import { mixColor } from '../utils'

const rows = 10
const cols = 14
const cell = 21
const gap = 3
const originX = 24
const originY = 24

function noise(row, col) {
  const value = Math.sin(row * 12.9898 + col * 78.233) * 43758.5453
  return value - Math.floor(value)
}

const cells = computed(() => {
  const list = []
  for (let row = 0; row < rows; row += 1) {
    for (let col = 0; col < cols; col += 1) {
      const n = noise(row + 1, col + 1)
      const treated = col >= 7
      const differential = [1, 3, 5, 8].includes(row)
      let intensity = 0.16 + n * 0.4
      if (differential) intensity += 0.2
      if (treated && differential) intensity += 0.1
      const color = differential && n > 0.55 ? '#fbbf24' : treated ? '#a78bfa' : '#2dd4bf'
      list.push({
        key: `${row}-${col}`,
        x: originX + col * (cell + gap),
        y: originY + row * (cell + gap),
        fill: mixColor('#101725', color, Math.min(0.86, intensity)),
      })
    }
  }
  return list
})

const gridWidth = cols * (cell + gap) - gap
const gridHeight = rows * (cell + gap) - gap
</script>

<template>
  <svg class="matrix-mark" viewBox="0 0 380 296" fill="none" aria-hidden="true">
    <defs>
      <linearGradient id="scan-gradient" x1="0" y1="0" x2="1" y2="0">
        <stop offset="0%" stop-color="#a78bfa" stop-opacity="0" />
        <stop offset="50%" stop-color="#a78bfa" stop-opacity="0.22" />
        <stop offset="100%" stop-color="#a78bfa" stop-opacity="0" />
      </linearGradient>
    </defs>

    <text class="axis-label" x="10" y="152" transform="rotate(-90 10 152)">GENES</text>

    <g class="cells">
      <rect
        v-for="item in cells"
        :key="item.key"
        :x="item.x"
        :y="item.y"
        :width="cell"
        :height="cell"
        rx="4"
        :fill="item.fill"
      />
    </g>

    <g class="scan">
      <rect
        :x="originX - 34"
        :y="originY - 6"
        width="46"
        :height="gridHeight + 12"
        fill="url(#scan-gradient)"
      />
      <rect
        :x="originX - 14"
        :y="originY - 6"
        width="2"
        :height="gridHeight + 12"
        fill="#c4b5fd"
        opacity="0.5"
      />
    </g>

    <g class="group-bars">
      <rect :x="originX" :y="originY + gridHeight + 10" :width="(gridWidth - 8) / 2" height="3" rx="1.5" fill="#2dd4bf" opacity="0.55" />
      <rect :x="originX + (gridWidth + 8) / 2" :y="originY + gridHeight + 10" :width="(gridWidth - 8) / 2" height="3" rx="1.5" fill="#a78bfa" opacity="0.6" />
    </g>

    <text class="group-label" :x="originX" :y="originY + gridHeight + 28">CONTROL · n=6</text>
    <text class="group-label treat" :x="originX + gridWidth" :y="originY + gridHeight + 28" text-anchor="end">TREATMENT · n=6</text>
    <text class="axis-label" :x="originX + gridWidth / 2" :y="originY + gridHeight + 46" text-anchor="middle">SAMPLES</text>
  </svg>
</template>

<style scoped>
.matrix-mark {
  width: 100%;
  height: auto;
  display: block;
  overflow: visible;
  filter: drop-shadow(0 18px 42px rgba(0, 0, 0, 0.55));
}

.cells rect {
  transition: fill 0.4s ease;
}

.scan {
  animation: sweep 7s cubic-bezier(0.45, 0, 0.55, 1) infinite;
}

.axis-label {
  font-family: var(--mono);
  font-size: 8.5px;
  letter-spacing: 0.22em;
  fill: #5a6478;
}

.group-label {
  font-family: var(--mono);
  font-size: 8.5px;
  letter-spacing: 0.14em;
  fill: #7eead9;
}

.group-label.treat {
  fill: #c4b5fd;
}

@keyframes sweep {
  0%,
  100% {
    transform: translateX(-40px);
    opacity: 0;
  }
  12% {
    opacity: 1;
  }
  88% {
    opacity: 1;
  }
  92% {
    transform: translateX(328px);
    opacity: 0;
  }
}

@media (prefers-reduced-motion: reduce) {
  .scan {
    display: none;
  }
}
</style>
