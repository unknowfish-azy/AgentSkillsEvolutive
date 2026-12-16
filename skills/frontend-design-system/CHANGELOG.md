# Changelog

本文件记录 `frontend-design-system` 的演进。格式参考 Keep a Changelog，版本号遵循 SemVer。

分支策略：一个技能一条分支（`skill/frontend-design-system`），叠加不覆盖。
成熟后（连续 3 个版本审计全绿、且在两个以上真实项目验证）回主干 `main`。

---

## [1.0.1] — 2026-12-16

### Fixed

- 修正断点档数笔误：摘要卡 README 与 `skill.json` 的 `capabilities` 原写「4 档断点」，实际规范为 5 档（1440 / 1280 / 900 / 768 / 390），与 `SKILL.md`、`layout-spec.md` 对齐。

---

## [1.0.0] — 2026-12-16

首版。从 `unknowfish-azy/yinling_medical` 的前端实现提取**方法**（而非配色），
重写为与框架、品牌无关的通用设计系统与交付规范。

### Added

**规范文档**（`references/`）
- `design-tokens.md`：令牌三层结构（原始色板 / 语义令牌 / 页面主题）、语义映射表、对比度参考、换肤 5 步流程、深色模式三原则、Element Plus 映射
- `layout-spec.md`：页面骨架、`.page-header` 三段式、CSS Grid 栅格（`minmax(0,1fr)` 防撑破）、5 档断点、组件形态（卡片/表格/表单/按钮/空状态）、4px 间距节奏、z-index 分层
- `motion-spec.md`：五条硬约定、三档时长、三条曲线、六个场景实现（路由方向感知/错峰/滚动揭示/卡片抬起/按压回弹/状态反馈）、无障碍降级、属性性能表
- `mobile-glass.md`：液态玻璃五手法（系统色板 / 材质四要素 / 连续圆角 / 动态细节 / 触控字号）、玻璃导航与底部安全区、深色玻璃、**三级降级**（不支持 backdrop-filter / 低端设备 / reduced-transparency）、不适用场景判断
- `accessibility.md`：10 类高频问题（对比度/alt/label/button-name/heading-order/div 冒充标题/焦点/纯颜色/aria-live/触控目标）、键盘可达性、语义化映射、14 项自查清单、10 分钟手工走查脚本
- `deploy-playbook.md`：四条必须做对的规则、Docker 三阶段、docker-compose、K8s（探针分工/滚动更新/preStop/安全上下文/readOnlyRootFilesystem 的坑）、Nginx 裸机 + 原子发布、云服务器检查清单、8 类常见故障、一键验证脚本

**样式模板**（`templates/styles/`）
- `tokens.css`：三层令牌 + 深色模式 + 页面主题覆写（4 套示例）+ Element Plus 映射
- `base.css`：骨架、排版、纸张噪点、滚动条、`.page` / `.page-header` / `.section-title` / `.panel` / `.stat-card` / 空状态 / 骨架屏 / 窄屏 / 打印
- `components.css`：卡片、表格（去竖线 + 数字列）、表单、按钮、标签、弹层、分页、进度、骨架、管理端窄屏卡片流
- `motion.css`：路由方向过渡、错峰入场、滚动揭示、卡片抬起、按压回弹、列表过渡、弹层、状态反馈、**reduced-motion 全量降级**
- `mobile-glass.css`：玻璃主题层 + 深色玻璃 + 三级降级

**布局与状态模板**（`templates/compose/`）
- `AppShell.vue`：侧栏 / 顶栏 / 移动抽屉、方向感知路由过渡、body 滚动锁
- `PageHeader.vue`：页面标题区（`h2` 语义 + 副文案 + 操作区插槽）
- `StatCard.vue`：统计卡（骨架态 / 趋势 / 四档 tone / 等宽数字）
- `EmptyState.vue`：四态空状态（空 / 筛选 / 错误 / 无权限）
- `useAsyncState.ts`：loading / error / empty / retry / 静默刷新 + 竞态保护 + 超时包装
- `app-entry.ts`：样式加载顺序、全局错误处理（渲染/请求/未捕获三级）、主题注入、上报占位

**部署模板**（`templates/deploy/`）
- `Dockerfile`：deps → build → runtime 三阶段，非 root，健康检查
- `nginx.conf`：SPA 回退、hash 资源一年缓存、`index.html` 不缓存、反向代理覆写 `X-Forwarded-*`、SSE 关缓冲、压缩、敏感路径拒绝
- `security-headers.conf`：nosniff / X-Frame-Options / Referrer-Policy / Permissions-Policy / CSP（含灰度上报版）
- `docker-compose.yml`：web + api + db，密码全走 `.env`，数据库 named volume + healthcheck
- `k8s/`：namespace + ConfigMap（Nginx 配置）、Secret 模板、Deployment + HPA + PDB、Service + Ingress + 可选 Certificate

**质量门禁**（`templates/checks/`）
- `visual-check.mjs`：四档视口（1440/1280/768/390）× 五类页面，浏览器自动探测（Edge/Chrome/Playwright），`reducedMotion: reduce` 防误报，SHA-256 比对
- `a11y-check.mjs`：axe-core WCAG 2.1 A/AA，serious/critical 硬门禁，JSON 报告，常见修法提示

**工程**
- `scripts/audit_ui.py`：14 项静态审计，`--json` / `--strict` / `--verbose`
- `.github/workflows/frontend-ci.yml`：五道门禁（lint / 类型+构建 / 无障碍 / 视觉回归 / 设计系统审计）

### 设计要点（相对常见 AI 生成前端）

| 常见做法 | 本 kit |
| --- | --- |
| 单层阴影卡片 | 双层阴影 + 负 spread（近处贴合 + 远处发散） |
| 实色灰描边 | 9% 半透明墨青（透出底色，更「纸」） |
| 表格竖线 | 去竖线 + 表头大写字距 + 行悬停 |
| 移动端表格横向滚动 | 退化成卡片流 |
| 空状态一句「暂无数据」 | 四态区分 + 下一步动作 |
| 加载态显示 0 或空白 | 骨架屏 |
| 动效随手写 0.3s | 三档 token |
| 无 reduced-motion | 全量降级（含 `0.01ms` 而非 `0ms`，避免 `transitionend` 不触发） |
| 玻璃拟态全局启用 | 只在移动布局启用 + 三级降级 |
| `index.html` 正常缓存 | `no-store`（白屏头号原因） |

### 自查基线

对模板自身运行 `audit_ui.py`：**通过 13 · 待补 0 · 缺失 0 · 不适用 1**。

---

## 待办（下一个版本候选）

- [ ] React 版组件（当前只有 Vue 3）
- [ ] 图表主题封装（ECharts / Chart.js 令牌映射）
- [ ] 数据表格组件（排序 / 筛选 / 列显隐 / 移动端卡片流一体）
- [ ] 表单校验与错误呈现规范
- [ ] i18n 与复数规则
- [ ] 图标系统与尺寸规范
- [ ] 打印样式专项（当前只有基础规则）
- [ ] `corner-shape: squircle` 渐进增强（Safari 18+）
- [ ] 性能预算门禁（Lighthouse CI / bundle size 上限）