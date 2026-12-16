# 布局与组件形态

---

## 一、页面骨架

```text
┌────────────────────────────────────────────────────────────┐
│ 侧栏 232px │  顶栏（移动端）/ 页面内容                      │
│            │  ┌──────────────────────────────────────────┐ │
│  品牌      │  │ .page        max-width 1480 居中          │ │
│  菜单组 1  │  │   .page-header  标题 + 副文案 + 操作区    │ │
│    · 项    │  │   .section-title 分组标题                 │ │
│  菜单组 2  │  │   .stat-card × N   统计卡                 │ │
│    · 项    │  │   .panel / .el-card 内容块                │ │
│            │  │   .el-table          数据表               │ │
│  ─────────  │  └──────────────────────────────────────────┘ │
│  底部插槽  │                                                │
└────────────────────────────────────────────────────────────┘
```

### `.page`

```css
.page {
  max-width: 1480px;
  margin: 0 auto;
  padding: 24px 34px 56px;
}
```

- `max-width: 1480px`：超过这个宽度，人眼扫一行要转头。数据表可以例外（见下）。
- 底部留 56px：给移动端固定底栏留空间，也避免最后一个卡片贴屏幕底。

### `.page-header`

三段式：

```text
┃ 标题（h2）            [操作区：按钮组]
┃ 副文案（一句话说明）
└──────────────────────────────────  1px 分隔线 + 120px 主色细线
```

- 标题左侧 4px 光柱是全站统一的「页面起点」标记。
- 副文案 `max-width: 76ch` —— 超过 76 字符一行，阅读会串行。
- 操作区 `flex-shrink: 0`，窄屏时整行换到标题下方。

**标题用 `h2` 不用 `h1`**：应用内已有全局 `h1`（品牌名），页面标题用 `h2` 才符合大纲顺序。纯静态站点可以 `h1`。

### `.section-title`

```text
● 分组名                                    右侧补充信息
```

圆点 + 4px 光晕，比「加粗 + 分割线」更轻。同一分组共享一种标记，扫一眼知道在哪个模块。

---

## 二、栅格

不用 12 栅格 —— 业务布局千变万化，12 栅格反而要算余数。用 CSS Grid + `auto-fit`：

```css
/* 统计卡：一行尽量多，窄屏自动减 */
.stats {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 16px;
}

/* 内容双栏：主内容 + 侧信息，窄屏塌成单栏 */
.split {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 320px;
  gap: 20px;
}

@media (max-width: 900px) {
  .split { grid-template-columns: minmax(0, 1fr); }
}
```

`minmax(0, 1fr)` 里的 `0` 很关键 —— 没有它，长文本/宽表格会把格子撑破，导致横向滚动。

---

## 三、断点

| 断点 | 目标 | 布局动作 |
| --- | --- | --- |
| ≥ 1440 | 设计稿基准 | 1480px 居中 |
| 1280 | 最常见笔记本 | 正常双栏 |
| 900 | 平板横屏 / 窄窗口 | `--app-gutter: 16px`，`.page-header` 换行，双栏塌单栏 |
| 768 | 平板竖屏 | 侧栏变抽屉，表格可横向滚动（仅此时允许） |
| 390 | iPhone 逻辑宽度 | 表格退化成卡片流，触控目标 ≥44px |

```css
@media (max-width: 900px) {
  :root { --app-gutter: 16px; }
  .page { padding: 16px var(--app-gutter) 40px; }
  .page-header { flex-direction: column; align-items: flex-start; gap: 12px; }
  .page-header h2 { padding-left: 14px; }
}
```

**不要在 480px 再加一套。** 390 已经是最小主流宽度，480 那套只会增加维护成本。

---

## 四、组件形态

### 卡片

```css
.el-card {
  border-radius: 22px;
  border: 1px solid var(--app-border);
  background: var(--app-surface);
  box-shadow: var(--app-shadow-sm);
  transition: box-shadow, border-color, transform;
}
.el-card:hover {
  border-color: var(--app-border-strong);
  box-shadow: var(--app-shadow-md);
  transform: translateY(-1px);   /* 只抬 1px，多了会抖 */
}
```

### 数据表

| 规则 | 原因 |
| --- | --- |
| 去竖线 | 数据表是从左到右读的，竖线切断视线 |
| 表头 `surface-2` 底 + 大写字距 | 与数据行区分，但不喧宾夺主 |
| 行悬停 `primary-soft` | 定位当前行 |
| 数字列 `tabular-nums` + 右对齐 | 小数点对齐才能比大小 |
| 空表 `min-height: 160px` | 避免表格塌成一条线 |

### 表格 → 卡片流（≤768px）

```html
<!-- 桌面 -->
<el-table class="admin-table-desktop">…</el-table>

<!-- 移动 -->
<div class="admin-mobile-cards">
  <div v-for="row in rows" class="admin-mobile-card">
    <div class="admin-mobile-card__head">
      <span class="admin-mobile-card__title">{{ row.name }}</span>
      <el-tag>{{ row.status }}</el-tag>
    </div>
    <div class="admin-mobile-card__row"><span class="k">时间</span><span class="v">{{ row.time }}</span></div>
  </div>
</div>
```

**为什么不是横向滚动**：手机上横向滚动表格需要精确的手指控制，且看不到表头，等于不可用。

### 按钮

| 类型 | 形态 |
| --- | --- |
| 主按钮 | 实心主色 + 微阴影 |
| 次按钮 | 1px 描边 + 透明底 |
| 文字按钮 | 无底无边框，仅颜色 |
| 危险 | 实心 coral |

按压反馈只做 `translateY(1px)`，不做 `scale` —— `scale` 会让按钮在列表里「跳」。

### 表单

- 输入框 34px（桌面）/ 44px（移动）。
- 聚焦：`1px 主色内描边 + 3px 主色 10% 外光晕`，不是只改边框色。
- 错误信息 12px，紧贴字段下方。

### 空状态

四种，不要合并：

| 类型 | 文案 | 动作 |
| --- | --- | --- |
| `empty` | 这里还没有内容 | 引导创建 |
| `filtered` | 没有符合条件的记录 | 清除筛选 |
| `error` | 内容加载失败 | 重试 |
| `forbidden` | 没有查看权限 | 联系管理员 |

---

## 五、间距节奏

只用 4px 栅格上的值：

```text
4 / 8 / 12 / 16 / 20 / 24 / 32 / 40 / 48
```

| 场景 | 值 |
| --- | --- |
| 图标与文字 | 8 |
| 表单字段内 | 6–8 |
| 卡片内边距 | 20 |
| 卡片之间 | 16 |
| 区块之间 | 24–28 |
| 页面区块之间 | 28–32 |

**不要出现 7px、13px、18px。** 这些值来自「目测微调」，三个月后没人说得清为什么。

---

## 六、层级（z-index）

不要在现场写 `9999`：

```text
--app-z-base: 0       普通内容
--app-z-sticky: 10    吸顶栏
--app-z-dropdown: 100 下拉菜单、tooltip
--app-z-drawer: 200   抽屉
--app-z-dialog: 300   对话框
--app-z-toast: 400    全局提示
```

一旦有人写了 9999，后面所有人都会写 10000，层级就失控了。

---

## 七、自检

```bash
python scripts/audit_ui.py --root ./web --only 03,04,08,09
```

重点看：
- 03 断点是否成体系
- 04 移动端触控是否 ≥44px
- 08 有没有 div 冒充标题
- 09 空状态是否区分场景