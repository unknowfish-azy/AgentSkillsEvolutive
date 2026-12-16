<!--
  空状态。三种必须区分的情况，不要都塞一句「暂无数据」：
    1. 真的没有（初次使用）→ 给下一步动作
    2. 筛选后没有 → 给「清除筛选」
    3. 加载失败 → 给「重试」，并且说明不是用户的问题

  用法：
    <EmptyState kind="empty" title="还没有用药计划" hint="添加第一个计划后，这里会显示提醒记录">
      <el-button type="primary">新建计划</el-button>
    </EmptyState>
-->
<template>
  <div class="app-empty" role="status">
    <div class="app-empty__icon" aria-hidden="true">{{ icon }}</div>

    <p class="app-empty__title">{{ resolvedTitle }}</p>
    <p v-if="resolvedHint" class="app-empty__hint">{{ resolvedHint }}</p>

    <div v-if="$slots.default" class="app-empty__actions">
      <slot />
    </div>

    <!-- 筛选无结果时，提供一个「清除筛选」的出口 -->
    <el-button v-else-if="kind === 'filtered'" text type="primary" @click="$emit('reset')">
      清除筛选条件
    </el-button>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(
  defineProps<{
    /** empty 真空 / filtered 筛选无结果 / error 加载失败 / forbidden 无权限 */
    kind?: 'empty' | 'filtered' | 'error' | 'forbidden'
    title?: string
    hint?: string
  }>(),
  { kind: 'empty' },
)

defineEmits<{ (e: 'reset'): void }>()

const ICONS = {
  empty: '◌',
  filtered: '⌕',
  error: '!',
  forbidden: '⊘',
} as const

const DEFAULTS = {
  empty: { title: '这里还没有内容', hint: '完成第一步后，内容会出现在这里。' },
  filtered: { title: '没有符合条件的记录', hint: '试着放宽筛选条件，或清除筛选。' },
  error: { title: '内容加载失败', hint: '这不是你的操作问题，请稍后重试。' },
  forbidden: { title: '没有查看权限', hint: '如需访问，请联系管理员开通。' },
} as const

const icon = computed(() => ICONS[props.kind])
const resolvedTitle = computed(() => props.title ?? DEFAULTS[props.kind].title)
const resolvedHint = computed(() => props.hint ?? DEFAULTS[props.kind].hint)
</script>

<style scoped>
.app-empty__actions {
  display: flex;
  gap: var(--app-space-2);
  margin-top: var(--app-space-2);
}
</style>