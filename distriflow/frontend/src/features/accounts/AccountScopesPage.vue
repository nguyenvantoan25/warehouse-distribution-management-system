<script setup lang="ts">
import { onMounted } from 'vue'
import { useRouter } from 'vue-router'
const router = useRouter()
onMounted(() => router.replace('/admin/accounts'))
</script>
<template><p>Đang chuyển đến quản lý tài khoản…</p></template>
