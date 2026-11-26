<script setup>
defineProps({
  en: { type: String, required: true },
  zh: { type: String, default: '' },
  flush: { type: Boolean, default: false },
})
</script>

<template>
  <section class="panel">
    <header class="panel-head">
      <div class="panel-title">
        <span class="en">{{ en }}</span>
        <span v-if="zh" class="zh">{{ zh }}</span>
      </div>
      <div class="panel-actions">
        <slot name="actions" />
      </div>
    </header>
    <div class="panel-body" :class="{ flush }">
      <slot />
    </div>
    <slot name="footer" />
  </section>
</template>
