<!--
  统计卡：一个大数字 + 一个标签 + 可选趋势。

  用法：
    <StatCard label="今日依从率" :value="95" unit="%" :trend="2.4" />
    <StatCard label="待处理告警" :value="3" tone="danger" />

  三条约定：
    1. 数字必须 tabular-nums，否则刷新时数字会左右跳。
    2. 趋势只在一行内显示，不要画迷你图 —— 小卡片塞图表必然糊。
    3. tone 只用 neutral / success / warn / danger 四档，别引入新色。
-->
<template>
  <div class="stat-card" :class="`stat-card--${tone}`" :data-tone="tone">
    <span class="stat-label">
      {{ label }}
      <span v-if="hint" class="stat-hint" :title="hint" aria-label="说明">?</span>
    </span>

    <div class="stat-value">
      <!-- 加载态用骨架，不要显示 0：0 会被误读成「真的没有」 -->
      <span v-if="loading" class="app-skeleton stat-value__skeleton" />
      <template v-else>
        {{ display }}
        <span v-if="unit" class="unit">{{ unit }}</span>
      </template>
    </div>

    <div v-if="trend !== undefined || foot" class="stat-foot">
      <span v-if="trend !== undefined" class="stat-trend" :class="trendClass">
        {{ trendIcon }} {{ Math.abs(trend) }}{{ trendUnit }}
      </span>
      <span v-if="foot" class="stat-foot__text">{{ foot }}</span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(
  defineProps<{
    label: string
    value: number | string
    unit?: string
    /** 趋势百分比，正数上升 */
    trend?: number
    /** 趋势单位，默认 % */
    trendUnit?: string
    foot?: string
    hint?: string
    tone?: 'neutral' | 'success' | 'warn' | 'danger'
    loading?: boolean
    /** 小数位 */
    digits?: number
  }>(),
  {
    trendUnit: '%',
    tone: 'neutral',
    loading: false,
    digits: 0,
  },
)

const display = computed(() => {
  if (typeof props.value === 'string') return props.value
  return props.value.toLocaleString('zh-CN', {
    minimumFractionDigits: props.digits,
    maximumFractionDigits: props.digits,
  })
})

const trendClass = computed(() => {
  if (props.trend === undefined) return ''
  return props.trend > 0 ? 'is-up' : props.trend < 0 ? 'is-down' : 'is-flat'
})

const trendIcon = computed(() => {
  if (props.trend === undefined) return ''
  return props.trend > 0 ? '↑' : props.trend < 0 ? '↓' : '→'
})
</script>

<style scoped>
.stat-card {
  position: relative;
  overflow: hidden;
}

/* 顶部一道 3px 主色线，比整卡染色克制 */
.stat-card::after {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 3px;
  background: var(--page-accent);
  opacity: 0.85;
}

.stat-card--success::after {
  background: var(--app-success);
}

.stat-card--warn::after {
  background: var(--app-warn);
}

.stat-card--danger::after {
  background: var(--app-danger);
}

.stat-hint {
  display: inline-grid;
  place-items: center;
  width: 14px;
  height: 14px;
  margin-left: 4px;
  border-radius: 50%;
  background: var(--app-surface-2);
  color: var(--app-text-muted);
  font-size: 10px;
  vertical-align: middle;
}

.stat-value__skeleton {
  display: inline-block;
  width: 96px;
  height: 28px;
  vertical-align: middle;
}

.stat-foot {
  display: flex;
  align-items: center;
  gap: var(--app-space-2);
  font-size: var(--app-text-xs);
  color: var(--app-text-muted);
}

.stat-trend {
  font-weight: var(--app-weight-semibold);
  font-variant-numeric: tabular-nums;
}

/* 涨绿跌红是美股习惯；国内业务默认「涨红跌绿」。
   这里用中性色 + 箭头表达，避免语义歧义。 */
.stat-trend.is-up {
  color: var(--app-success);
}

.stat-trend.is-down {
  color: var(--app-danger);
}

.stat-trend.is-flat {
  color: var(--app-text-muted);
}
</style>