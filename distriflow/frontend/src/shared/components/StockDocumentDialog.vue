<script setup lang="ts">
import BaseDialog from './BaseDialog.vue'
defineProps<{ title: string; busy: boolean }>()
defineEmits<{ close: [] }>()
</script>

<template>
  <BaseDialog :title="title" :busy="busy" wide class="stock-document-dialog" @close="$emit('close')">
    <slot/>
  </BaseDialog>
</template>

<style>
.stock-document-dialog{overflow:hidden;display:flex;flex-direction:column}
.stock-document-dialog>.base-dialog-body{overflow:auto;min-height:0;padding:0 24px}
.stock-document-dialog .module-detail{margin:0;border:0;box-shadow:none;min-width:0;overflow:visible;backdrop-filter:none}
.stock-document-dialog .ops-panel-heading{padding-left:0;padding-right:0;gap:12px;flex-wrap:wrap}
.stock-document-dialog .module-workflow{position:sticky;bottom:0;z-index:2;background:var(--color-surface,#fff);border-top:1px solid var(--color-border,#e2e8f0);padding:16px 0;margin:0;box-shadow:0 -8px 16px #172b3a06}
.stock-document-dialog .module-workflow .ops-actions{gap:8px;flex-wrap:wrap}
.stock-document-dialog .module-workflow textarea{max-height:90px}
.stock-document-dialog .ops-alert{margin:12px 0;overflow-wrap:anywhere}
.stock-document-dialog .df-subtitle{overflow-wrap:anywhere}
.stock-document-dialog .ops-table td{font-size:14px;line-height:1.6}
.stock-document-dialog .ops-table th{font-size:12px}
@media(max-width:600px){.stock-document-dialog>.base-dialog-body{padding:0 16px}.stock-document-dialog .module-workflow .ops-button{min-height:44px}.stock-document-dialog .module-workflow .ops-actions{display:grid;grid-template-columns:1fr}.stock-document-dialog .module-workflow .module-note{font-size:12px}}
</style>
