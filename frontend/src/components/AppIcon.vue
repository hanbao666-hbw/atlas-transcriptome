<script setup>
const ICONS = {
  grid: '<rect x="3.2" y="3.2" width="7.6" height="7.6" rx="2"/><rect x="13.2" y="3.2" width="7.6" height="7.6" rx="2"/><rect x="3.2" y="13.2" width="7.6" height="7.6" rx="2"/><rect x="13.2" y="13.2" width="7.6" height="7.6" rx="2"/>',
  activity: '<path d="M3 12h4l2.6-7 4.2 14L16.4 12H21"/>',
  scatter: '<path d="M4 20V4M4 20h16" opacity=".35"/><circle cx="8" cy="15" r="1.7"/><circle cx="11.5" cy="9.5" r="1.7"/><circle cx="15.5" cy="13" r="1.7"/><circle cx="18.5" cy="7.5" r="1.7"/><circle cx="17" cy="17" r="1.7"/>',
  pathway: '<circle cx="6" cy="6" r="2.1"/><circle cx="18" cy="8" r="2.1"/><circle cx="9" cy="18" r="2.1"/><circle cx="18.5" cy="17" r="2.1"/><path d="M8 6.8l8 .7M7 7.6l1.6 8.5M11 17.6l5.4-.3M16.4 9.4l1.4 5.6"/>',
  book: '<path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v15.5H6.5A2.5 2.5 0 0 0 4 21z"/><path d="M4 18.5V5.5M8 7.5h8M8 11h5.5"/>',
  file: '<path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4M9 12h6M9 16h4"/>',
  upload: '<path d="M12 16V4M7 9l5-5 5 5M4 20h16"/>',
  download: '<path d="M12 4v12M7 11l5 5 5-5M4 20h16"/>',
  filter: '<path d="M4 5h16l-6.2 7.2V18L10 20v-7.8z"/>',
  target: '<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="3.4"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3"/>',
  swap: '<path d="M4 8h13M13 4l4 4-4 4M20 16H7M11 12l-4 4 4 4"/>',
  play: '<path d="M8 5.5l10 6.5-10 6.5z" fill="currentColor" stroke="none"/>',
  refresh: '<path d="M20 12a8 8 0 1 1-2.4-5.7M20 4v5h-5"/>',
  trash: '<path d="M4 7h16M9 7V5h6v2M6 7l1 13h10l1-13M10 11v6M14 11v6"/>',
  copy: '<rect x="9" y="9" width="11" height="11" rx="2"/><path d="M15 5H6a2 2 0 0 0-2 2v9"/>',
  alert: '<path d="M12 4l9 16H3z"/><path d="M12 10v4M12 17h.01"/>',
  info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 8h.01"/>',
  arrow: '<path d="M5 12h13M13 6l6 6-6 6"/>',
  check: '<path d="M5 12.5l4.5 4.5L19 7"/>',
  spark: '<path d="M12 3v4M12 17v4M3 12h4M17 12h4M5.6 5.6l2.8 2.8M15.6 15.6l2.8 2.8M18.4 5.6l-2.8 2.8M8.4 15.6l-2.8 2.8"/>',
  chevron: '<path d="M9 6l6 6-6 6"/>',
  layers: '<path d="M12 3l9 5-9 5-9-5z"/><path d="M3 13l9 5 9-5"/>',
  dna: '<path d="M8 3c0 7 8 11 8 18M16 3c0 7-8 11-8 18M9 7h6M9.6 11h4.8M9.6 15h4.8"/>',
  flask: '<path d="M9 3h6M10 3v5.2L4.8 17a2 2 0 0 0 1.7 3h11a2 2 0 0 0 1.7-3L14 8.2V3"/><path d="M7.6 14h8.8"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  minus: '<path d="M5 12h14"/>',
  search: '<circle cx="11" cy="11" r="6.5"/><path d="M16 16l4.5 4.5"/>',
}

defineProps({
  name: { type: String, required: true },
  size: { type: Number, default: 0 },
})
</script>

<template>
  <svg
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    stroke-width="1.6"
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
    :style="size ? { width: `${size}px`, height: `${size}px` } : null"
    v-html="ICONS[name] || ICONS.info"
  />
</template>
