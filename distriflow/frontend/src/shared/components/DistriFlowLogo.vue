<script setup lang="ts">
defineProps<{ dark?: boolean; compact?: boolean; full?: boolean }>()
</script>
<template>
  <span class="tth-brand" :class="{ 'tth-brand-dark': dark, 'tth-brand-full': full }" role="img" aria-label="TTH Logistics">
    <img v-if="full" src="/logo-tth-clean.png" alt="" width="1254" height="1254" class="tth-logo-full" decoding="async" fetchpriority="high"/>
    <template v-else>
      <svg class="tth-brand-symbol" viewBox="90 150 1080 650" aria-hidden="true" focusable="false"><image href="/logo-tth-clean.png" width="1254" height="1254"/></svg>
      <span v-if="!compact" class="tth-brand-name"><b>TTH <span>Logistics</span></b></span>
    </template>
  </span>
</template>
<style scoped>
.tth-brand{display:inline-flex;align-items:center;gap:10px;max-width:100%;flex-shrink:0;vertical-align:middle;line-height:1.2}
.tth-brand-symbol{display:block;width:64px;height:44px;flex-shrink:0;border-radius:10px;background:#f0f5ff}
.tth-brand-name{display:block;white-space:nowrap}.tth-brand-name b{display:block;color:#07508e;font-size:17px;font-weight:800;letter-spacing:-.035em}.tth-brand-name b span{color:#d96b00}.tth-brand-name small{display:block;margin-top:5px;color:#64748b;font-size:11px;letter-spacing:.025em;font-weight:500}
.tth-brand-dark .tth-brand-name b{color:#fff}.tth-brand-dark .tth-brand-name b span{color:#ffad48}.tth-brand-dark .tth-brand-name small{color:#b7c7db}
.tth-brand-full{display:flex;justify-content:center;width:100%}.tth-logo-full{display:block;width:220px;max-width:100%;height:auto;border-radius:18px}
@media(max-width:480px){.tth-brand-symbol{width:56px;height:40px}.tth-brand-name b{font-size:16px}.tth-brand-name small{font-size:10px}.tth-logo-full{width:190px}}
</style>
