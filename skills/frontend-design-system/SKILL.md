---
name: frontend-design-system
description: 一套可直接落地的前端设计系统与交付规范，覆盖设计令牌、页面骨架、组件形态、PC/移动双端响应式、动效降级、无障碍门禁、视觉回归、容器化与云服务器部署。当用户要用 AI 创建 Web 项目并希望「一上来就有完善的前端设计」时使用，也用于审查已有前端在视觉一致性、响应式、无障碍、部署配置上的缺陷。不用于纯后端接口项目，也不替代具体业务组件库。
---

# Frontend Design System

> 版本 v1.0.0 ｜ 分支 `skill/frontend-design-system` ｜ 来源：`unknowfish-azy/yinling_medical`

给 AI 建 Web 项目时**一开始就套上**的设计系统与交付规范。默认栈：Vue 3 + Vite + TypeScript + Element Plus，但令牌与规范本身与框架无关。

它不是一堆好看的颜色，而是**一条从设计令牌到云服务器部署的完整链路**：令牌 → 骨架 → 组件 → 双端 → 动效 → 门禁 → 部署。每一环都有可验证的标准。

---

## 什么时候用

- 新建 Web 项目，希望第一版就有像样的视觉与响应式，而不是「先写功能后面再美化」。
- 已有项目视觉混乱：颜色靠猜、间距不统一、窄屏破版、深色模式没做。
- 要把一个 PC 端项目扩成 PC + 移动双端。
- 要补齐上线前的部署配置：Docker、Nginx、K8s、缓存策略、安全响应头。
- 要加质量门禁：视觉回归 + 无障碍检查。

## 什么时候不要用

- 纯后端 / 接口项目（用 `web-auth-admin-kit` 那类）。
- 设计稿已经由专业设计师给出且要求像素级还原 —— 本 kit 是基线，不是替代设计。
- 强品牌 VI 场景（需先替换第 1 层色板，见 `references/design-tokens.md`）。
- 纯静态营销页 / 单页落地页（不需要这套复杂度）。

---

## 目录

```text
skills/frontend-design-system/
├── SKILL.md                        # 本文件
├── README.md
├── CHANGELOG.md
├── references/
│   ├── design-tokens.md            # 令牌三层结构 + 换肤方法 + 语义映射表
│   ├── layout-spec.md              # 页面骨架、栅格、断点、组件形态
│   ├── motion-spec.md              # 动效五约 + 各场景时长/曲线
│   ├── mobile-glass.md             # 移动端液态玻璃主题
│   ├── accessibility.md            # 无障碍规范与自查清单
│   └── deploy-playbook.md          # Docker / Nginx / K8s 部署手册
├── templates/
│   ├── styles/
│   │   ├── tokens.css              # ★ 设计令牌（唯一定义处）
│   │   ├── base.css                # 骨架 + 排版 + 通用块
│   │   ├── components.css          # 卡片/表格/表单/按钮/标签/弹层
│   │   ├── motion.css              # 动效层 + reduced-motion 降级
│   │   └── mobile-glass.css        # 移动端玻璃主题层
│   ├── compose/
│   │   ├── AppShell.vue            # 布局壳（侧栏/顶栏/抽屉/路由过渡）
│   │   ├── PageHeader.vue          # 页面标题区
│   │   ├── StatCard.vue            # 统计卡（含骨架/趋势）
│   │   ├── EmptyState.vue          # 空状态（四态）
│   │   ├── useAsyncState.ts        # loading/error/empty/retry 封装
│   │   └── app-entry.ts            # 样式加载顺序 + 全局错误 + 主题注入
│   ├── deploy/
│   │   ├── Dockerfile              # 三阶段：deps → build → runtime
│   │   ├── nginx.conf              # SPA 回退 + 缓存 + 反代 + 压缩
│   │   ├── security-headers.conf   # 安全响应头 + CSP
│   │   ├── docker-compose.yml      # web + api + db
│   │   └── k8s/                    # namespace/configmap/secret/deploy/svc/ingress
│   └── checks/
│       ├── visual-check.mjs        # 四档视口视觉回归
│       └── a11y-check.mjs          # axe-core WCAG 2.1 AA
├── scripts/
│   └── audit_ui.py                 # ★ 静态审计：14 项设计系统落地检查
└── .github/workflows/
    └── frontend-ci.yml             # 五道门禁
```

---

## 六步落地

### 1. 铺令牌（唯一必须第一步做的事）

```bash
cp templates/styles/tokens.css src/styles/
```

**在动任何组件之前先定令牌。** 顺序反了，后面每个组件都要返工。

先回答三个问题：

| 问题 | 影响 |
| --- | --- |
| 主色是什么？ | 只选**一个**。多主色 = 没有主色 |
| 底色偏冷还是偏暖？ | 冷灰显「工具」，暖纸显「内容」。选定后不要混用 |
| 提示色有几个？ | 建议 2 个：warn（需要注意）+ danger（破坏性） |

### 2. 铺骨架与组件层

```bash
cp templates/styles/{base,components,motion,mobile-glass}.css src/styles/
```

按 `app-entry.ts` 的顺序 import，顺序错了会互相覆盖。

### 3. 铺布局壳

```bash
cp templates/compose/AppShell.vue src/components/
```

侧栏菜单用 `NavGroup[]` 描述，路由过渡方向由菜单序号决定（不是路径字符串比较 —— 多级菜单下会乱）。

### 4. 双端适配

| 端 | 做法 |
| --- | --- |
| PC | 默认样式，`--app-max-width: 1480px` 居中 |
| 平板 | `@media (max-width: 900px)` 收边距、标题区换行 |
| 手机 | 布局根挂 `.glass-mobile`，表格退化成卡片流 |

**关键判断**：数据表在 390px 下不是「横向滚动」，而是**换形态**。横向滚动在手机上等于不可用。

### 5. 接门禁

```bash
npm i -D playwright-core axe-core
mkdir -p tests/visual/baseline
node templates/checks/visual-check.mjs --base-url http://127.0.0.1:4173 --update   # 生成基线
node templates/checks/visual-check.mjs --base-url http://127.0.0.1:4173            # 比对
node templates/checks/a11y-check.mjs --base-url http://127.0.0.1:4173
```

### 6. 部署

```bash
docker build -t my-app:1.0.0 -f templates/deploy/Dockerfile .
```

详见 `references/deploy-playbook.md`。

---

## 设计系统六条铁律

### 铁律 1：页面里不出现裸色值

```css
/* ❌ */
.title { color: #102724; }

/* ✅ */
.title { color: var(--app-text); }
```

令牌是唯一的改动点。改一处，全站跟着变。
`audit_ui.py` 的 01 项会数裸 hex 的数量。

### 铁律 2：主色只用在「需要被看见」的地方

```text
大面积：底色、卡片、描边        ← 低饱和
中面积：按钮、选中态、进度       ← 主色
小面积：警告点、必填星号、徽标   ← 提示色
```

反过来（大面积主色 + 小面积点缀）会显得廉价，这是最常见的设计事故。

### 铁律 3：卡片要「浮」不要「贴」

单层阴影的卡片像贴纸，双层才浮起来：

```css
--app-shadow-sm:
  0 1px 2px rgba(10, 47, 43, 0.04),        /* 近处：贴合 */
  0 10px 26px -20px rgba(10, 47, 43, 0.3); /* 远处：发散 */
```

负的 spread（`-20px`）是关键 —— 它让远处那层只在边缘出现，不会糊一圈。

### 铁律 4：动效只用三档时长

```css
--app-duration-fast: 140ms;   /* 按压、hover */
--app-duration-base: 240ms;   /* 常规过渡 */
--app-duration-slow: 420ms;   /* 弹层、抽屉、页面进入 */
```

现场写 `0.3s` 会让动效逐渐失控 —— 三个月后你会看到 15 种不同的时长。

### 铁律 5：动效必须能关

```css
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    transition-duration: 0.01ms !important;
  }
  /* 位移类必须彻底去掉，否则只剩「闪」更难受 */
  .stagger-item, .route-forward-enter-from { transform: none !important; }
}
```

前庭敏感用户看到大面积位移会生理不适。这一段不能删。

### 铁律 6：空/加载/错误三态必须分开

```text
加载  → 骨架屏（不是 0，不是空白）
空    → 说明下一步做什么（不是「暂无数据」）
筛选空 → 提供「清除筛选」
错误  → 说明不是用户的问题 + 重试
无权限 → 说明找谁开通
```

用 `0` 代替加载态是最常见的事故：用户看到 0 会以为真的没有数据。

---

## 断点与形态

| 断点 | 目标 | 布局动作 |
| --- | --- | --- |
| ≥ 1440 | 设计稿基准 | 最大宽度 1480px 居中 |
| 1280 | 最常见笔记本 | 正常双栏 |
| 900 | 平板横屏 / 窄窗口 | 收边距到 16px，标题区换行 |
| 768 | 平板竖屏 | 侧栏变抽屉，表格可横向滚动 |
| 390 | iPhone 逻辑宽度 | 表格退化成卡片流，触控目标 ≥44px |

```css
@media (max-width: 900px) {
  :root { --app-gutter: 16px; }
  .page-header { flex-direction: column; align-items: flex-start; }
}
```

---

## 14 项落地检查

```bash
python scripts/audit_ui.py --root ./web --strict
```

| # | 检查项 | 为什么重要 |
| --- | --- | --- |
| 01 | 设计令牌未落地 | 裸 hex 是视觉混乱的根源 |
| 02 | 没有页面级主题机制 | 多模块产品无法区分品牌感 |
| 03 | 缺少响应式断点 | 窄屏必然破版 |
| 04 | 移动端触控目标过小 | 44px 以下在手机上点不中 |
| 05 | 动效时长随意写 | 三个月后会有 15 种时长 |
| 06 | 没有系统偏好适配 | 前庭敏感用户会不适 |
| 07 | 无障碍属性缺失 | 读屏用户无法使用 |
| 08 | div 冒充标题 | 标题跳转失效，SEO 丢结构 |
| 09 | 空状态只写「暂无数据」 | 用户不知道下一步做什么 |
| 10 | 加载态用 0 糊弄 | 用户以为「真的没有数据」 |
| 11 | 没有错误态 | 接口 500 时白屏 |
| 12 | 图片未优化 | 长列表卡顿 + 滚动跳动 |
| 13 | 部署配置缺失 | 刷新子路由 404、旧版 JS 白屏 |
| 14 | 没有视觉/无障碍门禁 | 样式回归只能靠人眼 |

自检基线（对本 kit 自身模板）：**通过 13 · 待补 0 · 缺失 0 · 不适用 1**。

---

## 常见坑

| 现象 | 原因 | 处理 |
| --- | --- | --- |
| 组件库样式和设计系统打架 | 没映射 `--el-*` 变量 | 在 tokens.css 里补 Element Plus 映射 |
| 部署后白屏 | `index.html` 被缓存，指向已删除的 hash 文件 | `location = /index.html { add_header Cache-Control no-store }` |
| 刷新子路由 404 | Nginx 没有 SPA 回退 | `try_files $uri $uri/ /index.html` |
| 移动端玻璃变「半透明污渍」 | 浏览器不支持 `backdrop-filter` | 加 `@supports not (...)` 退回实色 |
| 深色模式下主色糊成一片 | 直接取反颜色 | 主色提亮一档（`#0f766e` → `#2bb3a6`） |
| 长列表掉帧 | 在 `width`/`height` 上做动画 | 只动 `transform`/`opacity` |
| 移动端底部按钮被 home bar 挡住 | 没处理安全区 | `padding-bottom: env(safe-area-inset-bottom)` |
| 视觉回归天天误报 | 动效没关 | 截图上下文设 `reducedMotion: 'reduce'` |

---

## 移植到新项目

1. 改 `tokens.css` 第 1 层色板（品牌色），同步第 2 层语义映射。
2. `app-entry.ts` 里按实际路径改 import。
3. `AppShell.vue` 的 `menus` 换成你的路由表。
4. `nginx.conf` 里 `proxy_pass http://api:8080/` 换成你的后端地址。
5. `k8s/` 里的镜像地址、域名、TLS secret 换成你的。
6. 跑 `audit_ui.py --strict`，14 项全绿再上线。
7. 生成视觉基线并接进 CI。