---
name: virtual-ops-scene-3d
description: Build or extend Sentinel virtual ops 3D sandbox pages with deterministic prediction, floating badges and drill report exports. Use when changing virtual-scene pages, prediction badges or report exports. Do not use for plain list or form pages.
version: 0.1.0
status: beta
---

# 虚拟运维 3D 场景

维护 `/sentinel/virtual-scene` 这类「3D 沙盒 + 失误操作后果预测」页面。核心原则：推演是确定性的纯函数，3D 只是投影；任何视觉都必须能由 domain 快照重放。

## 分层与职责

| 层 | 文件 | 职责 |
| --- | --- | --- |
| domain | `frontend/src/domain/sentinel/virtualOpsScene.js` | 拓扑、操作目录、状态注入、逐步推演、汇总、峰值预测、报告文本 |
| composable | `frontend/src/composables/useVirtualOpsScene.js` | 选择操作、生成时间线、播放/暂停/定位、派生 computed |
| 3D 组件 | `frontend/src/components/sentinel/VirtualOpsScene3D.vue` | 纯渲染：网格、链路、徽章、射线拾取、静态 SVG 降级 |
| 页面 | `frontend/src/views/sentinel/VirtualOpsSceneView.vue` | 目录、KPI、级联步骤、时间线、导出与播报 |

新增能力按「domain 纯函数 → composable 状态 → 组件渲染 → 页面交互」顺序落地，禁止把推演逻辑写进组件。

## Domain 约定

- 所有导出必须纯函数、无副作用、同一输入输出恒定，可直接用 `node:test` 断言。
- 状态初始化走 `baselineState(topology)`，每 tick 用 `stepState(state, topology)` 推进，`snapshot()` 存时间线，禁止共享可变引用。
- 操作目录 `OPERATION_CATALOG` 每条字段：`id / label / cn / kind / targetId / risk / description / consequenceBrief / mitigation`。目标可以是机柜、交换机、路由器、网关、空调、链路或业务服务。
- 新增操作三件套：目录条目 + `applyOperation` 分支 + `stepState` 中的传导规则；需要多目标时用 `targetIds` 数组，`targetId` 保留为主目标供 UI 定位。
- 状态色只认 `STATUS_RANK / STATUS_LABELS / STATUS_COLORS`，3D、徽章、侧栏、报告全部引用同一常量，禁止散落 hex。
- 汇总用 `summarize(timeline, op)`：受影响面按时间线并集统计，峰值取最坏值，避免末帧恢复低估影响。
- 前向预测用 `predictAssetPeaks(topology, timeline)`：返回 `{ id, label, kind, worstStatus, firstBadTick, rackId?, criticality? }`，只含 `worstStatus !== 'ok'` 的资产。
- 报告用 `buildDrillReport(...)`（Markdown）与 `buildDrillReportHtml(...)`（自包含 HTML），两者共用内部 `reportModel` 排序；缺参返回空串，绝不产出半截报告。

### 关键时刻语义

- `T+0` 是操作注入时刻；`firstBadTick` 是整段时间窗内首次达到峰值状态的 tick。
- 持续型故障（断电、配置误删、VLAN 隔离）用布尔标记表达；间歇型故障（OSPF 抖动、光功率衰减）用「奇数坏 tick」表达并标记 `transient`，且不向依赖方传导。
- 可恢复故障（批量重启）用倒计时字段表达，恢复 tick 时清理供电标记，并让「刚重启完成机柜」上的服务跳过上一帧的依赖级联，避免服务因依赖死锁无法恢复。
- 服务依赖级联保留 1 tick 滞后：`downDeps` 命中后下一 tick 才中断，便于时间线看到扩散过程。

## 3D 预测徽章

- WebGL 模式用 HTML 覆盖层而非 3D 文字：每帧把资产世界坐标投影到屏幕，再写 `transform`，保证文字清晰且可点击。
- 徽章文案统一走一个 `predictionText(p)`，例如 `订单服务 预测将中断 · T+2`；静态 SVG 降级复用同一函数，避免两套文案漂移。
- 防重叠用纵向装箱 `packBadges(items, h)`：按 y 排序后逐个下推，`BADGE_H` 固定，宽度测一次缓存到 `badgeWidths`，不要每帧读布局。
- 点击徽章 emit `focus-prediction`：页面侧暂停播放、选中资产（服务映射到宿主机架）、`seek(firstBadTick)` 并播报。
- 无 WebGL、轻量模式、减少动态或窄屏时切静态 SVG：正交投影、同样带预测徽章，不加载 three 渲染循环。
- 核心资产（`criticality === 'core'`）徽章做视觉强调，但颜色仍来自 `STATUS_COLORS`。

## 报告导出

- Markdown 用于复盘留档；HTML 用于归档与打印，必须自包含：内联样式、无脚本、无外部资源。
- HTML 中所有动态文本先 `escHtml`，表格与胶囊用 `STATUS_COLORS` 上色；`@media print` 设 A4、避免卡片跨页截断。
- 打印 / PDF 在新窗口写入同一份 HTML 后 `print()`；弹窗被拦截时退化为下载 HTML 并播报。
- 所有导出物必须带「预测态 · 演示虚拟数据，不作为真实变更决策依据」声明。
- 文件名带 `op.id` 与时间戳，Blob URL 延迟释放，避免下载被中断。

## 无障碍与降级

- 读屏播报用 sr-only 的 `role="status" aria-live="polite"`，只在「选择操作 / 定位徽章 / 导出」等显式操作时更新，播放中不逐帧播报。
- 操作按钮用 `aria-pressed`，滑块用 `aria-valuetext` 输出 `T+n` 与状态；画布容器给 `role="img"` 与描述性 `aria-label`。
- 页面底部固定标注「预测态 / 基线态 / 实测态」三态，演示页不冒充真实监控。

## 性能

- three 体积大：页面用 `defineAsyncComponent(() => import('...VirtualOpsScene3D.vue'))`，让页面骨架与侧栏先渲染；路由本身必须懒加载。
- 不要在 `vite.config` 里调大 `chunkSizeWarningLimit` 掩盖体积；应让 three 只在需要它的路由/组件加载。
- 动画统一走项目 `motionScheduler` 的共享 rAF，并在减少动态或轻量模式下停用；组件卸载时释放几何体、材质、渲染器与事件监听。
- 构建后核对 `dist` 产物：3D 组件与 `vendor-three` 应为独立 chunk，且 `index.html` 不 preload 它们。

## 验证顺序

```bash
cd frontend
npx eslint <改动文件> --max-warnings 0
node --test test/virtual-ops-scene.test.mjs   # 该文件用 node:test，不是 vitest
npx vite build
```

浏览器验收 `http://localhost:5173/sentinel/virtual-scene`：选择操作后立刻出现预测徽章与 T+n；点击徽章能定位；导出 Markdown / HTML 均可打开；打印预览分页正常；窄屏或减少动态时退化为静态拓扑。

## 数据红线

拓扑、温度、流量、影响面全部由确定性公式生成，标注为演示虚拟数据；不请求真实机房接口，不伪造「实测」来源，不把预测结果写成变更决策依据。
