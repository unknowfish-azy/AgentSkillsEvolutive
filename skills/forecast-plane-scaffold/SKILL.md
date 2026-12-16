---
name: forecast-plane-scaffold
description: 在 SmartOpsAgent 里脚手架一个 sentinel 组下的"主证据面"页面（带 canvas 主图、侧栏卡片、底部信息条、三态数据、G5 降级）。Use when 用户要求在 sentinel 或其他导航组下新增一个类似预测面、监控面、分析面的可视化主页面。Do not use for 纯列表页、纯表单页、纯文档页。
version: 0.1.0
status: beta
---

# Forecast Plane Scaffold

在 SmartOpsAgent 项目里新增一个 sentinel 组下的"主证据面"页面时，按本流程走。流程从预测面 `/sentinel/forecast` 抽取，已验证可落地、测试不退。

## 1. 先判定落位

**方案 A（默认）：放在 SENTINEL 组末尾**
- 预测面属于"哨兵在看"的能力，operator 视角下 SENTINEL 是最后一个可见组，挂在这里导航最底部刚好是它。
- 与守护 Agent 相邻，形成"阈值建议 → 预测越界"的连续阅读。

**方案 B：放在 MODELS 组末尾**
- 仅当你认为"这是模型能力、应由模型中心承载"时才选。
- 路由改为 `/forecast`（去掉 `/sentinel/` 前缀），导航挂到 MODELS children。

**不要做的事**：不要改 MainLayout.vue 来隐藏鲸/水母——本页自带静音风格；不要碰 global.css / variables.css。

## 2. P0 配置层：三个文件精确改法

### 2.1 路由 `frontend/src/router/index.js`

在 sentinel 相关路由之后（guardian 之后）插入：

```js
{ path: 'sentinel/forecast', name: 'ForecastPlane',
  component: () => import('../views/sentinel/ForecastPlaneView.vue'),
  meta: { ...routeMetaFor('ForecastPlane'), section: 'FORECAST / 预测面' } },
```

**规则**：懒加载、name 用 PascalCase、meta 用 `routeMetaFor` 兜底。

### 2.2 导航 `frontend/src/navigation/personalSystemNavigation.js`

在 SENTINEL children 数组末尾加：

```js
{ label: 'FORECAST', cn: '预测面', routeName: 'ForecastPlane', to: '/sentinel/forecast' }
```

### 2.3 元数据 `frontend/src/navigation/routeMetadata.js`

在 routeMetadata 对象里加（放在 AdminControlCenter 之前即可）：

```js
ForecastPlane: Object.freeze({ personalGroup: 'sentinel', pageFlow: null }),
```

`pageFlow: null` 表示该页不是命令流程的一站，避免和 COMMAND CENTER 混在一起。

### 2.4 立刻跑一次

```bash
cd frontend && npx vite build
```

如果构建报路径别名错误——本项目**没有 `@/` 别名**，所有 import 用相对路径（如 `../../visual/motionScheduler.js`）。

## 3. 数据层骨架

新建 `frontend/src/domain/forecast/syntheticSeries.js`，包含：

1. `SENSORS` 常量数组（每个传感器：key/cn/en/unit/base/amp/period/phase/warn/crit/digits/low）
2. `valueAt(sensor, t)` — 确定性合成值（正弦叠加 + 慢漂移 + 平滑噪声）
3. `forecastAt(sensor, t, h, modelBias)` — 预测：当前值 + 阻尼趋势 + 向均值收敛
4. `bandAt(sensor, t, h)` — p10-p90 区间宽度 ∝ √h
5. `historySeries` / `forecastSeries` / `crossingEvents` / `buildDemoPayload`

**硬要求**：每个 demo 序列带 `demo: true` 标记；页面必须双重声明（DEMO 角标 + 页脚声明）。

## 4. Canvas 主图组件模板

新建 `frontend/src/components/forecast/ForecastChart.vue`。核心要点：

### 4.1 DPR + ResizeObserver 固定模板

```js
const canvas = canvasRef.value
const dpr = window.devicePixelRatio || 1
const rect = canvas.getBoundingClientRect()
if (rect.width === 0 || rect.height === 0) return
const needResize = canvas.width !== Math.round(rect.width * dpr) ||
                   canvas.height !== Math.round(rect.height * dpr)
if (needResize || dpr !== lastDpr) {
  canvas.width = Math.round(rect.width * dpr)
  canvas.height = Math.round(rect.height * dpr)
  canvas.style.width = `${rect.width}px`
  canvas.style.height = `${rect.height}px`
  lastDpr = dpr
}
ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
```

### 4.2 不要用 ECharts

本页需要"区间 + 阈值 + 游标 + 越界点 + 残差条"的一体化绘制，ECharts 的 markArea/series 组合会带来 3 个 canvas + 主题冲突。用单 canvas。

### 4.3 颜色从 CSS 变量读

```js
const styles = getComputedStyle(host)
const c_accent = styles.getPropertyValue('--fc-accent').trim() || '#2496ED'
```

不要硬编码颜色。

### 4.4 y 轴取整（避免假精度）

```js
function niceStep(raw) {
  const power = Math.pow(10, Math.floor(Math.log10(Math.max(1e-6, raw))))
  const norm = raw / power
  const step = norm <= 1 ? 1 : norm <= 2 ? 2 : norm <= 2.5 ? 2.5 : norm <= 5 ? 5 : 10
  return step * power
}
```

### 4.5 阈值出视野的退化

阈值若在数据范围之外，不硬拉坐标轴——退化为右上/右下的边缘标记（`预警 96.0 ↑`）。

## 5. 三态 composable 模板

新建 `frontend/src/composables/useForecastSeries.js`：

四态：`loading` → `live` / `demo` / `offline`

```js
export function useForecastSeries({ metric = 'ect', horizon = 30 }) {
  const state = ref('loading')
  const payload = ref(null)
  const metric = ref(metric)
  const horizon = ref(horizon)

  async function fetchLive() { /* 走 utils/request，失败 setOffline */ }
  function useDemo() { payload.value = buildDemoPayload(...); state.value = 'demo' }
  function retry() { fetchLive() }

  // 首次挂载：尝试 live，1s 超时自动 demo
  function boot() { fetchLive(); setTimeout(() => state.value === 'loading' && useDemo(), 1000) }

  watch([metric, horizon], () => state.value === 'demo' ? useDemo() : fetchLive())
  onBeforeUnmount(() => abort?.abort())

  return { state, payload, metric, horizon, boot, useDemo, retry }
}
```

**硬规则**：接口失败**不自动 fallback demo**——进入 offline，用户点"查看演示数据集"按钮才切 demo。

## 6. G5 四重降级清单

在页面里写一个 computed，任一命中 = 禁回放：

```js
const g5BlockPlayback = computed(() => {
  if (reducedMotion.value) return true
  if (isReducedMotionMode.value) return true        // visualMode
  if (isLightweightVisualMode.value) return true    // visualMode
  if (isDegraded()) return true                     // motionScheduler
  if (window.innerWidth <= 760) return true         // 窄屏
  return false
})
```

回放调度走 `motionScheduler.subscribe(fn, { fps: 30, id: 'forecast-playback' })`，**不要**裸写 requestAnimationFrame。暂停时 `stopLoop?.()` 自动清零订阅。

## 7. 动效门禁

| 门禁 | 要求 |
| --- | --- |
| G3 | scoped style、入场 `animation-fill-mode: backwards`、不覆盖 hover |
| G5 | 上面四重降级 + `prefers-reduced-motion` 默认不自动回放 |
| G6 | 无接口时显示 `—`，不编造假数；图表容器固定高（460/340） |
| G7 | 红=越界/故障、琥珀=预警；**不用绿色表示上涨** |
| G8 | 零 backdrop-filter、零粒子、零极光、零扫光、零 WebGL |
| G9 | 不在本页挂神经网络脉冲（已在 `/agent/trace`） |

**禁止**：count-up 数字滚动、视野切换的补间动画、粒子/扫光/红绿涨跌。

## 8. 组件目录结构

```
frontend/src/
├── domain/forecast/syntheticSeries.js
├── composables/useForecastSeries.js
├── components/forecast/
│   ├── ForecastChart.vue          # 主图 canvas
│   ├── ForecastResidual.vue       # 残差条 canvas
│   ├── ForecastModelCard.vue      # 结构 + 指标
│   ├── ForecastGates.vue          # 门控权重
│   ├── ForecastCrossings.vue      # 越界列表
│   ├── ForecastTraining.vue       # loss + 门禁
│   └── ForecastSources.vue        # 数据源表
└── views/sentinel/ForecastPlaneView.vue
```

## 9. 验收底线

每次新增/修改后必须：

```bash
cd frontend && npx vite build                            # 必须通过
cd frontend && node --test "test/**/*.test.mjs"          # 必须全绿，0 退
```

如果改了导航结构，更新对应测试断言（如 `personal-system-navigation.test.mjs`）。

浏览器目测：1440 宽下主图 460px 高、右侧 344px 三卡、底部两栏；120s 视野下越界列表有内容；DEMO 角标和页脚声明都在。

## 10. 不要做的事

- ❌ 声称"按视频逐帧复刻"——参考来源只写"标题语义"
- ❌ 引用 B站 BV 号作为来源
- ❌ 在 `/agent/trace` 之外再挂神经网络脉冲
- ❌ 用 ECharts 重画独立图表
- ❌ 把演示数据当成接口兜底（offline 必须是 `—`）
- ❌ 预测越界自动改阈值/建工单/触发脚本
- ❌ 引入新依赖（图表库、动画库）
