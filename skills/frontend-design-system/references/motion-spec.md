# 动效规范

> 动效是唯一「看不见但感受得到」的部分。做对了用户说不出所以然，做错了只会觉得「有点卡」。

---

## 五条硬约定

| # | 约定 | 违反的后果 |
| --- | --- | --- |
| 1 | 时长只用三档 token | 三个月后会有 15 种时长，没人说得清哪个对 |
| 2 | 位移 ≤ 30px | 幅度大了会晕，中老年用户尤其明显 |
| 3 | 必须支持 `prefers-reduced-motion` | 前庭敏感用户会生理不适 |
| 4 | 只动 `transform` / `opacity` / `box-shadow` | 动 `width`/`height` 会触发重排，长列表掉帧 |
| 5 | 同屏错峰入场总时长 ≤ 600ms | 超过就变成「等它动完」 |

---

## 三档时长

```css
--app-duration-fast: 140ms;   /* 按压、hover、开关 */
--app-duration-base: 240ms;   /* 常规过渡、下拉、tooltip */
--app-duration-slow: 420ms;   /* 弹层、抽屉、页面进入 */
```

**怎么选**：

| 场景 | 时长 | 理由 |
| --- | --- | --- |
| 按钮按下 | 140ms | 必须「立刻」，慢了像坏掉 |
| hover 变色 | 140–240ms | 快了察觉不到，慢了拖沓 |
| 下拉/弹窗出现 | 240ms | 有「展开」的过程感 |
| 抽屉滑入 | 420ms | 距离远，需要更长 |
| 页面路由切换 | 240ms | 再长会觉得「在加载」 |

---

## 三条曲线

```css
--app-ease-out: cubic-bezier(0.22, 1, 0.36, 1);      /* 出场：快起慢收 */
--app-ease-in-out: cubic-bezier(0.65, 0, 0.35, 1);   /* 往返：两头减速 */
--app-ease-spring: cubic-bezier(0.34, 1.4, 0.64, 1); /* 回弹：只给被点中的东西 */
```

| 曲线 | 用在哪 | 为什么 |
| --- | --- | --- |
| `ease-out` | 元素进入、淡入 | 快起慢收符合「物体停下」的物理直觉 |
| `ease-in-out` | 滑块、抽屉、循环动画 | 两头都减速，不突兀 |
| `ease-spring` | 按钮按压、点赞 | 回弹只该给「被操作的对象」，大面积用会廉价 |

---

## 场景实现

### 1. 路由切换（方向感知）

前进（菜单往下点）与后退（返回）方向相反：

```css
.route-forward-enter-from {
  opacity: 0;
  transform: translate3d(26px, 0, 0) scale(0.988);
  filter: blur(3px);
}
```

三个细节：

- 用 `out-in` 模式：旧页先撤、新页再进。图表类页面不会因为容器仍在过渡而算错尺寸。
- `scale(0.988)` 让「推入」有纵深感，不只是平移。
- `blur(3px)` 在移动端去掉 —— 小屏 GPU 余量小，整页模糊收益不高。

**方向怎么判断**：用菜单序号，不是路径字符串比较。`/a/b` 与 `/a/c` 字符串差异大但视觉上是平级。

### 2. 错峰入场

```html
<div v-for="(item, i) in list" class="stagger-item" :style="{ '--i': i }">
```

```css
.stagger-item {
  animation: stagger-in 420ms var(--app-ease-out) forwards;
  animation-delay: calc(var(--i, 0) * 40ms);
}
```

**必须封顶**：`--i` 超过 15 后不再递增（`min(i, 15)`），否则第 30 项要等 1.2 秒。

### 3. 滚动揭示

```css
.reveal-on-scroll { opacity: 0; transform: translate3d(0, 14px, 0); transition: …; }
.reveal-on-scroll.is-visible { opacity: 1; transform: none; }
```

配 `IntersectionObserver`，`threshold: 0.15`。

**注意**：首屏内容不要用滚动揭示 —— 首屏应该立刻可见，否则 LCP 会变差。

### 4. 卡片抬起

```css
.card-lift:hover {
  transform: translateY(-2px);
  box-shadow: var(--app-shadow-md);
}
```

只抬 2px。超过 4px 在密集列表里会造成视觉抖动。

### 5. 按压回弹

```css
.press-spring:active {
  transform: scale(0.97);
  transition: transform 120ms var(--app-ease-spring);
}
```

移动端可以 `scale(0.97)`，桌面端用 `translateY(1px)` —— 桌面上缩放会让按钮「跳」。

### 6. 状态反馈

| 效果 | 用法 |
| --- | --- |
| 呼吸 | 加载中、等待中（`2.4s` 循环，`opacity 1 → 0.55`） |
| 一次性脉冲 | 操作成功（`620ms`，只闪一次，**不循环**） |
| 数字滚动 | 统计数字变化，配 JS，CSS 只保证 `tabular-nums` |

循环动画只用于「确实在等待」的场景。常驻循环动画会持续消耗 GPU 并分散注意力。

---

## 无障碍降级

这一段不能删：

```css
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
    scroll-behavior: auto !important;
  }

  /* 位移类必须彻底去掉 —— 只剩「闪」比不动更难受 */
  .stagger-item,
  .reveal-on-scroll,
  .route-forward-enter-from,
  .dialog-rise-enter-from {
    transform: none !important;
    filter: none !important;
  }

  .card-lift:hover,
  .press-spring:active {
    transform: none !important;
  }
}
```

`0.01ms` 而不是 `0ms`：`0ms` 在某些浏览器上会让 `transitionend` 事件不触发，导致依赖该事件的逻辑卡住。

---

## 性能

| 属性 | 是否触发布局 | 是否触发绘制 | 建议 |
| --- | --- | --- | --- |
| `transform` | 否 | 合成层 | ✅ 随便用 |
| `opacity` | 否 | 合成层 | ✅ 随便用 |
| `box-shadow` | 否 | 是 | ⚠️ 少量用 |
| `filter` | 否 | 是 | ⚠️ 移动端避免 |
| `width` / `height` | **是** | 是 | ❌ 动画里禁用 |
| `top` / `left` | **是** | 是 | ❌ 动画里禁用 |
| `background-color` | 否 | 是 | ⚠️ 小面积可以 |

**`will-change` 不要滥用**：只给「即将动画」的元素，且动画结束后移除。常驻 `will-change: transform` 会强制创建合成层，吃显存。

---

## 自检

```bash
# transition 里有没有裸时长
grep -rn "transition.*[0-9]\+ms\|transition.*0\.[0-9]\+s" src/styles/ src/views/

# 有没有在动画里动 width/height
grep -rn "@keyframes" -A8 src/ | grep -E "width|height|top:|left:"
```

或：

```bash
python scripts/audit_ui.py --root ./web --only 05,06
```