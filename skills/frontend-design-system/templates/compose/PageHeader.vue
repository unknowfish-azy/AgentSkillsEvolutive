<!--
  页面标题区。全站统一「页面起点」的视觉标记。

  用法：
    <PageHeader title="用药记录" sub="本周共 21 次提醒，依从率 95%">
      <el-button type="primary">导出</el-button>
    </PageHeader>

  为什么不用 h1：应用内页面已有全局 h1（品牌名），页面标题用 h2 才符合大纲顺序。
  无障碍要求：标题必须是真标题元素，不能用 div 加粗冒充。
-->
<template>
  <header class="page-header">
    <div class="page-header__main">
      <h2>{{ title }}</h2>
      <p v-if="sub" class="page-sub">{{ sub }}</p>
      <slot name="sub" />
    </div>

    <div v-if="$slots.default" class="page-actions">
      <slot />
    </div>
  </header>
</template>

<script setup lang="ts">
defineProps<{
  /** 页面标题 */
  title: string
  /** 一句话说明，最多 76 字符宽 */
  sub?: string
}>()
</script>