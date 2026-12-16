# 无障碍规范

> 无障碍不是「加分项」。它是 WCAG AA 的硬性要求，也是无障碍诉讼里最常见的诉由。
> 而且它同时改善 SEO、移动端体验与老年用户可用性 —— 成本高、收益广。

---

## 门禁标准

| 等级 | 要求 | 是否阻断 |
| --- | --- | --- |
| `critical` | 页面完全不可用 | ✅ 阻断 |
| `serious` | 显著影响使用 | ✅ 阻断 |
| `moderate` | 部分场景受阻 | ⚠️ 记录 |
| `minor` | 建议改进 | ⚠️ 记录 |

```bash
node templates/checks/a11y-check.mjs --base-url http://127.0.0.1:4173 --fail-on serious
```

---

## 高频问题与修法

### 1. 对比度不足（`color-contrast`）

最常见，也最容易漏。

| 变量 | 对 `--app-surface` 对比度 | 能用于 |
| --- | --- | --- |
| `--app-text` | ≈ 14.8:1 | 任何文字 |
| `--app-text-sub` | ≈ 8.1:1 | 正文 |
| `--app-text-muted` | ≈ 5.6:1 | **≥14px 的次要文字** |
| `--app-text-muted` 在 `--app-surface-2` 上 | ≈ 5.1:1 | 仍合格，但别再降 |

**规则**：正文不要用 `--app-text-muted`。它是给时间戳、单位、占位符用的。

```css
/* ❌ 正文用 muted，小字号下不合格 */
.desc { color: var(--app-text-muted); font-size: 13px; }

/* ✅ */
.desc { color: var(--app-text-sub); font-size: 13px; }
```

### 2. 图片没有 alt（`image-alt`）

```html
<!-- 信息图：写内容 -->
<img src="chart.png" alt="2026 年 1-6 月依从率从 82% 升至 95%">

<!-- 装饰图：空 alt，让读屏跳过 -->
<img src="divider.svg" alt="">

<!-- ❌ 不要 -->
<img src="chart.png">
```

### 3. 表单没有标签（`label`）

```html
<!-- ✅ -->
<label for="email">邮箱</label>
<input id="email" type="email" />

<!-- ✅ 只有 placeholder 不够 -->
<input aria-label="邮箱" placeholder="you@example.com" />
```

`placeholder` 会在输入后消失，且不关联 `<label>`，读屏不会读。

### 4. 图标按钮没有名字（`button-name`）

```html
<!-- ❌ -->
<button><svg>…</svg></button>

<!-- ✅ -->
<button aria-label="关闭"><svg aria-hidden="true">…</svg></button>
```

`aria-hidden="true"` 加在装饰性 svg 上，避免读屏念出无意义的路径。

### 5. 标题层级跳级（`heading-order`）

```html
<h2>页面标题</h2>
<h4>小节</h4>     <!-- ❌ 跳过了 h3 -->
<h3>小节</h3>     <!-- ✅ -->
```

层级用于导航，不是用于字号。要改字号用 CSS。

### 6. 用 div 冒充标题

```html
<!-- ❌ -->
<div class="title">用药记录</div>

<!-- ✅ -->
<h2 class="title">用药记录</h2>
```

`audit_ui.py` 的 08 项专门查这个。

### 7. 焦点不可见

```css
/* ❌ 很多人会写这个 */
*:focus { outline: none; }

/* ✅ */
:focus-visible {
  outline: 2px solid var(--page-accent);
  outline-offset: 2px;
}
```

键盘用户靠焦点环定位。去掉 `outline` 等于让键盘用户迷路。

### 8. 只靠颜色传达信息

```html
<!-- ❌ 色盲用户看不出 -->
<span style="color: green">已发货</span>

<!-- ✅ 颜色 + 图标 + 文字 -->
<span class="tag tag--success">✓ 已发货</span>
```

### 9. 动态内容不播报（`aria-live`）

```html
<!-- 登录失败、表单校验错误必须播报 -->
<p role="alert">{{ error }}</p>

<!-- 加载完成、数量变化用 polite -->
<p aria-live="polite">共 {{ count }} 条</p>
```

`role="alert"` = `aria-live="assertive"`，用于错误。普通更新用 `polite`。

### 10. 触控目标过小

| 平台 | 最小值 |
| --- | --- |
| iOS (HIG) | 44 × 44 pt |
| Android (Material) | 48 × 48 dp |
| WCAG 2.5.8 (AA) | 24 × 24 CSS px |

按最严的 44px 做。

---

## 键盘可达性

每个可交互元素必须能用键盘操作：

| 元素 | 要求 |
| --- | --- |
| 链接 | `Tab` 聚焦，`Enter` 激活 |
| 按钮 | `Tab` 聚焦，`Enter` / `Space` 激活 |
| 自定义控件 | `role` + `tabindex="0"` + 键盘事件 |
| 弹层 | 打开时焦点移入，`Esc` 关闭，关闭后焦点回到触发按钮 |
| 抽屉 | 同上 |
| 表格排序 | 表头可聚焦，`Enter` 切换排序 |

**不要用 `<div onclick>` 做按钮。** 它不可聚焦、不可键盘激活、读屏不识别。

---

## 语义化

| 场景 | 用什么 |
| --- | --- |
| 页面标题 | `h1`（全站一次） |
| 区块标题 | `h2` |
| 小节标题 | `h3` |
| 导航 | `<nav>` + `aria-label` |
| 主内容 | `<main>` |
| 页脚 | `<footer>` |
| 数据表 | `<table>` + `<th scope="col">` |
| 表单错误汇总 | `<div role="alert">` |

**不要用 `role` 复刻原生语义。** `<button>` 已经有了 `role="button"`，再加一遍是噪音。

---

## 动效与无障碍

```css
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    transition-duration: 0.01ms !important;
  }
  .stagger-item, .route-forward-enter-from { transform: none !important; }
}
```

前庭敏感用户看到大面积位移动画会恶心、眩晕。这不是「偏好」，是生理反应。

---

## 语言与朗读

```html
<html lang="zh-CN">
```

混排英文术语时：

```html
<span lang="en">AgentCore</span>
```

数字与单位之间不加空格（中文习惯）：`95%`、`3 天` —— 但用 `&nbsp;` 防止换行拆开：`95&nbsp;%`。

---

## 自查清单

上线前逐项打勾：

- [ ] 全站文字对比度达 AA（`a11y-check.mjs` 无 serious/critical）
- [ ] 所有 `<img>` 有 `alt`（装饰图为 `alt=""`）
- [ ] 所有表单控件有 `<label for>` 或 `aria-label`
- [ ] 所有图标按钮有可读名称
- [ ] 标题层级不跳级，一屏只有一个 `h1`
- [ ] 没有 `<div onclick>` 冒充按钮
- [ ] 焦点环可见（Tab 走一遍全站）
- [ ] 弹层/抽屉打开时焦点移入，`Esc` 可关闭
- [ ] 动态错误有 `role="alert"`
- [ ] 状态不只靠颜色区分（有图标或文字）
- [ ] 触控目标 ≥ 44px
- [ ] `prefers-reduced-motion` 下无位移
- [ ] `<html lang>` 正确
- [ ] 键盘能完成主流程（注册 → 登录 → 核心操作）

---

## 自动化

```bash
# axe-core，WCAG 2.1 A/AA
node templates/checks/a11y-check.mjs --base-url http://127.0.0.1:4173

# 设计系统里的无障碍项（07/08/09）
python scripts/audit_ui.py --root ./web --only 07,08,09
```

自动化能覆盖约 30–40% 的问题（对比度、alt、label、层级）。
剩下的（焦点顺序、朗读流畅度、键盘流程）必须手工走一遍。

---

## 手工走查脚本（10 分钟）

1. **只用键盘**完成注册、登录、一个核心操作。中途不能丢焦点、不能卡住。
2. **关掉所有 CSS**（浏览器 DevTools），看内容顺序是否仍然合理。
3. **放大到 200%**，看布局是否破版、内容是否被截断。
4. **开系统「减弱动效」**，看是否还有大面积位移。
5. **用读屏**（NVDA / VoiceOver）读一遍首页标题结构，听是否混乱。