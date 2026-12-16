# frontend-design-system

> 一套可直接落地的前端设计系统与交付规范
> 版本 v1.0.0 ｜ 分支 `skill/frontend-design-system`
> 来源：[`unknowfish-azy/yinling_medical`](https://github.com/unknowfish-azy/yinling_medical)
> 默认栈：Vue 3 + Vite + TypeScript + Element Plus（令牌与规范本身与框架无关）

---

## 它解决什么问题

用 AI 生成的 Web 项目，前端通常长这样：

- 颜色是散的：`#0f766e`、`#0d9488`、`#14b8a6` 混着用，改品牌要全文搜索
- 间距是猜的：7px、13px、18px，三个月后没人说得清为什么
- 只有一套色：想给某个模块换主题色，得改全局
- 窄屏破版：表格在手机上横向滚动，按钮只有 28px 高
- 没有深色模式，没有 `prefers-reduced-motion`
- 空状态只有一句「暂无数据」，加载中是空白或 0
- 部署后白屏：`index.html` 被缓存，指向已删除的 hash 文件
- 刷新子路由 404：Nginx 没有 SPA 回退
- 没有任何质量门禁，样式回归靠人眼

这个 kit 把上面每一条都给出**可执行的做法 + 可验证的标准**。

它提取自 `yinling_medical` 的前端实现 —— 那个项目的价值不在「暖白纸 + 青绿」这套配色，
而在**方法**：令牌分层、页面级主题、三档动效、四档视口门禁、多阶段构建。
这些方法换任何品牌、任何框架都成立。

---

## 能力边界

**覆盖**

| 能力 | 做法 |
| --- | --- |
| 设计令牌 | 三层结构（原始色板 / 语义令牌 / 页面主题），页面只出现第 2 层 |
| 换肤 | 只改第 1 层 + 同步第 2 层映射，5 步完成 |
| 页面骨架 | `.page` / `.page-header` / `.section-title` / `.panel` |
| 组件形态 | 卡片、表格、表单、按钮、标签、弹层、分页、空状态 |
| 响应式 | 5 档断点（1440 / 1280 / 900 / 768 / 390） |
| 双端 | PC 默认样式；移动端挂 `.glass-mobile`，表格退化卡片流 |
| 动效 | 三档时长 + 三条曲线 + 六个场景 + `prefers-reduced-motion` 降级 |
| 无障碍 | 10 类高频问题修法 + 14 项自查清单 + axe-core 门禁 |
| 布局组件 | `AppShell` / `PageHeader` / `StatCard` / `EmptyState` |
| 状态封装 | `useAsyncState`（loading / error / empty / retry 四态） |
| 部署 | Dockerfile 三阶段、Nginx 缓存策略、docker-compose、K8s 全套 |
| 质量门禁 | 视觉回归（四档视口）+ 无障碍（WCAG 2.1 AA）+ 静态审计 |
| CI | 五道门禁，可直接抄 |

**不覆盖**

- 具体业务组件（订单、消息、图表等）
- 设计稿的像素级还原（本 kit 是基线，不是替代设计）
- 强品牌 VI 场景（需先替换第 1 层色板）
- 图表库选型与封装
- i18n 方案

---

## 目录

```text
skills/frontend-design-system/
├── SKILL.md                    # 主文档：六步落地、六条铁律、14 项检查、常见坑
├── README.md                   # 本文件
├── CHANGELOG.md
├── references/
│   ├── design-tokens.md        # 令牌三层结构 + 换肤流程 + 对比度表
│   ├── layout-spec.md          # 页面骨架、栅格、断点、组件形态、间距、层级
│   ├── motion-spec.md          # 动效五约、三档时长、六个场景、性能表
│   ├── mobile-glass.md         # 液态玻璃五手法 + 三级降级
│   ├── accessibility.md        # 10 类高频问题 + 14 项自查 + 手工走查脚本
│   └── deploy-playbook.md      # Docker / compose / K8s / Nginx + 验证脚本
├── templates/
│   ├── styles/                 # 5 个 CSS：tokens / base / components / motion / mobile-glass
│   ├── compose/                # 4 个 Vue 组件 + 2 个 TS（状态封装、应用入口）
│   ├── deploy/                 # Dockerfile / nginx / security-headers / compose / k8s
│   └── checks/                 # visual-check.mjs / a11y-check.mjs
├── scripts/
│   └── audit_ui.py             # 14 项静态审计，--strict 可接 CI
└── .github/workflows/
    └── frontend-ci.yml         # 五道门禁
```

---

## 30 秒上手

```bash
cd skills/frontend-design-system

# 1. 铺令牌与样式层
cp templates/styles/*.css src/styles/

# 2. 铺布局与组件
cp templates/compose/*.vue src/components/
cp templates/compose/*.ts  src/composables/

# 3. 按 app-entry.ts 的顺序 import 样式

# 4. 跑审计
python scripts/audit_ui.py --root . --strict
```

---

## 六条铁律（速记）

| # | 铁律 | 一句话 |
| --- | --- | --- |
| 1 | 页面里不出现裸色值 | 令牌是唯一改动点 |
| 2 | 主色只用在需要被看见的地方 | 大面积低饱和 + 小面积高饱和 |
| 3 | 卡片要「浮」不要「贴」 | 双层阴影 + 负 spread |
| 4 | 动效只用三档时长 | 140 / 240 / 420ms |
| 5 | 动效必须能关 | `prefers-reduced-motion` 那一段不能删 |
| 6 | 空/加载/错误三态必须分开 | 不要用 0 代替加载态 |

---

## 三条最容易踩的坑

### 1. 部署后白屏

`index.html` 被缓存，指向已被删除的 hash 文件。

```nginx
location = /index.html {
    add_header Cache-Control "no-store, no-cache, must-revalidate";
}
```

### 2. 组件库和设计系统打架

没映射 `--el-*` 变量，Element Plus 会用自己的蓝色，和你的青绿并排出现。
`tokens.css` 里已经写好映射表，照抄即可。

### 3. 移动端玻璃变「半透明污渍」

浏览器不支持 `backdrop-filter` 时，半透明材质失去模糊支撑，只剩脏。
必须加 `@supports not (...)` 退回实色。

---

## 审计脚本

```bash
python scripts/audit_ui.py --root ./web            # 人类可读
python scripts/audit_ui.py --root ./web --json     # CI 消费
python scripts/audit_ui.py --root ./web --strict   # 有 FAIL 退出码 2
python scripts/audit_ui.py --root ./web -v         # 打印证据
```

14 项：令牌、主题、响应式、触控、动效、系统偏好、无障碍属性、标题语义、
空状态、加载态、错误态、图片、部署、门禁。

自检基线（对本 kit 自身模板）：**通过 13 · 待补 0 · 缺失 0 · 不适用 1**。

---

## 演进记录

| 版本 | 变化 |
| --- | --- |
| v1.0.0 | 首版。6 份规范文档、5 个 CSS 层、6 个布局/状态模板、5 个部署模板、2 个门禁脚本、14 项审计、五道 CI |

后续演进在 `CHANGELOG.md`。新分支从 `skill/frontend-design-system` 切出，叠加不覆盖。

---

## 来源与许可

设计方法与规范提取自 [`unknowfish-azy/yinling_medical`](https://github.com/unknowfish-azy/yinling_medical) 的前端实现（`global.css` / `ios-family.css` / `motion.css` / 门禁脚本 / 部署配置）；
本 kit 的代码为按通用场景重写，不含原项目业务逻辑与品牌文案。

许可：MIT。