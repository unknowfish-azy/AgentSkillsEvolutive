# 移动端液态玻璃主题

> 只在一个布局内生效，不要全局启用。

---

## 为什么不做全局

| 场景 | 玻璃拟态 | 结论 |
| --- | --- | --- |
| 手机 | 符合 iOS 视觉语言，材质感强 | ✅ 用 |
| 桌面 | 大尺寸 blur 显得廉价，且与「纸感」冲突 | ❌ 不用 |
| 低端 Windows | `backdrop-filter` 掉帧明显 | ❌ 不用 |
| 内容密集的管理后台 | 半透明底 + 密集文字 = 可读性下降 | ❌ 不用 |

用法：布局根节点挂 `.glass-mobile`，**只在移动布局挂**。

```html
<div :class="{ 'glass-mobile': isMobile }">
```

---

## 五条手法

### 1. 系统色板 + 语义化标签色

```css
--ios-blue: #007aff;
--ios-green: #34c759;
--ios-orange: #ff9500;
--ios-red: #ff3b30;

--ios-label: #1c1c1e;                       /* 主文字 */
--ios-label-2: rgba(60, 60, 67, 0.62);      /* 次文字 */
--ios-label-3: rgba(60, 60, 67, 0.32);      /* 占位/禁用 */
--ios-separator: rgba(60, 60, 67, 0.14);    /* 分割线 */
```

**用 `rgba` 而不是实色灰**：半透明文字能透出底下的材质，与玻璃语言一致。

### 2. 液态玻璃四要素

```css
--ios-glass: rgba(255, 255, 255, 0.72);      /* 半透明材质 */
--ios-glass-border: rgba(255, 255, 255, 0.66); /* 极细白描边 */
--ios-blur: blur(30px) saturate(180%);        /* 高饱和模糊 */
--ios-glass-shadow:
  0 1px 1px rgba(15, 23, 42, 0.04),           /* 贴地 */
  0 18px 44px -28px rgba(15, 23, 42, 0.45),   /* 浮起 */
  inset 0 1px 0 rgba(255, 255, 255, 0.92);    /* 顶部高光 */
```

四者缺一不可：

- 只有半透明 → 「污渍」
- 只有模糊 → 脏
- 只有阴影 → 普通卡片
- **顶部高光是关键** —— 它模拟玻璃边缘的光线折射，没有它就没有「材质」感

`saturate(180%)` 让模糊后的背景更鲜艳，避免发灰。

### 3. 连续圆角

```text
卡片  20–24px
弹层  26–28px
按钮  999px（胶囊）
输入  14px
```

**连续圆角（squircle）**：iOS 用的是超椭圆，CSS 里用 `border-radius` 只能近似。
想要更接近，可以用 `corner-shape: squircle`（Safari 18+），或接受近似。

### 4. 动态细节

```css
--ios-spring: cubic-bezier(0.32, 1.28, 0.44, 1);  /* 按压回弹 */
--ios-ease: cubic-bezier(0.32, 0.72, 0, 1);       /* 页面推入 */
--ios-press-duration: 120ms;                      /* 按压要「立刻」 */
```

| 交互 | 效果 |
| --- | --- |
| 按钮按下 | `scale(0.97)` + spring，120ms |
| 卡片点按 | 轻抬 1px + 阴影加深 |
| 弹层出现 | 上浮 18px + `scale(0.98)` |
| 页面推入 | 位移 26px，**不带模糊**（小屏 GPU 余量小） |

### 5. 触控与字号

```css
.el-button { min-height: 44px; font-size: 15px; }
.el-input__wrapper { min-height: 44px; }
```

| 项 | 桌面 | 移动 |
| --- | --- | --- |
| 按钮高度 | 34px | **44px** |
| 输入框高度 | 34px | **44px** |
| 正文字号 | 14px | **15px** |
| 点击区间距 | 8px | **12px** |

44px 是 Apple HIG 的最小值。低于这个数，拇指点不中。

---

## 玻璃导航栏与底部标签栏

```css
.glass-mobile .app-bar,
.glass-mobile .tab-bar {
  position: sticky;
  z-index: var(--app-z-sticky);
  background: var(--ios-glass);
  backdrop-filter: var(--ios-blur);
  border-bottom: 0.5px solid var(--ios-separator);
}
```

`0.5px` 描边：在 2x/3x 屏上会渲染成 1 物理像素，比 1px 更细。不支持 0.5px 的浏览器会向下取整到 1px，可接受。

底部标签栏必须处理安全区：

```css
.tab-bar { padding-bottom: env(safe-area-inset-bottom, 0); }
.page    { padding-bottom: calc(72px + env(safe-area-inset-bottom, 0)); }
```

---

## 深色玻璃

```css
@media (prefers-color-scheme: dark) {
  .glass-mobile {
    --ios-glass: rgba(28, 28, 30, 0.72);
    --ios-glass-strong: rgba(28, 28, 30, 0.9);
    --ios-glass-border: rgba(255, 255, 255, 0.14);
    --ios-glass-shadow:
      0 1px 1px rgba(0, 0, 0, 0.4),
      0 18px 44px -28px rgba(0, 0, 0, 0.8),
      inset 0 1px 0 rgba(255, 255, 255, 0.08);   /* 高光变弱 */
  }
}
```

深色下**高光必须减弱**（0.92 → 0.08）。深底上的强高光会变成「一条白线」，很突兀。

---

## 三级降级

玻璃拟态是最容易「翻车」的效果，必须有降级路径。

### 降级 1：不支持 `backdrop-filter`

```css
@supports not ((backdrop-filter: blur(1px)) or (-webkit-backdrop-filter: blur(1px))) {
  .glass-mobile .el-card,
  .glass-mobile .panel {
    background: var(--app-surface);   /* 退回实色 */
    border: 1px solid var(--app-border);
  }
}
```

没有模糊的玻璃就是「半透明污渍」，必须退回实色。

### 降级 2：低端设备关模糊

```css
.glass-mobile.reduced-fx .el-card {
  backdrop-filter: none;
  background: var(--ios-glass-strong);
}
```

检测方式：

```ts
// 粗略判断：内存 < 4GB 或 CPU 核心 ≤ 4 视为低端
const lowEnd = (navigator as any).deviceMemory < 4 || navigator.hardwareConcurrency <= 4
if (lowEnd) root.classList.add('reduced-fx')
```

`blur(30px)` 在移动端是最贵的属性，比阴影贵一个数量级。

### 降级 3：`prefers-reduced-transparency`（Safari 17+）

```css
@media (prefers-reduced-transparency: reduce) {
  .glass-mobile .el-card {
    background: var(--app-surface);
    backdrop-filter: none;
  }
}
```

用户在系统里关了「降低透明度」，就必须尊重。

---

## 什么时候不该用玻璃

| 场景 | 原因 |
| --- | --- |
| 长文本阅读页 | 半透明底 + 长文 = 可读性下降 |
| 数据密集表格 | 行多时底色透出会造成视觉噪音 |
| 表单密集页 | 输入框本身需要实底才可辨识 |
| 低对比度内容 | 玻璃底会让对比度不可控 |

**判断标准**：如果一块区域用户需要「读」，就用实底；如果只需要「点」，可以用玻璃。

---

## 自检

```bash
# 有没有全局启用玻璃
grep -rn "glass-mobile" src/ | grep -v "class="

# 有没有处理降级
grep -rn "@supports not\|reduced-fx\|prefers-reduced-transparency" src/styles/

# 触控目标
python scripts/audit_ui.py --root ./web --only 04
```