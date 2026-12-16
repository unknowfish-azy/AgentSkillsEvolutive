# 设计令牌

> 令牌是设计系统的唯一事实来源。这一层定错了，后面全部返工。

---

## 三层结构

```text
第 1 层  原始色板   --c-ink-900 / --c-teal-600 / --c-paper-200
         ↓ 语义映射
第 2 层  语义令牌   --app-text / --app-primary / --app-bg
         ↓ 页面覆写
第 3 层  主题令牌   --page-accent / --page-glow-a
```

**页面里只该出现第 2 层。** 第 1 层是给设计师改品牌用的，第 3 层是给布局层按路由切换用的。

为什么不能只有两层：

- 只有 1 层 → 每个组件都要记住「主色是哪个 hex」，改品牌要全文搜索
- 只有 2 层 → 换个模块想换主题色，得改全局

---

## 第 1 层：原始色板

| 组 | 变量 | 用途 | 备注 |
| --- | --- | --- | --- |
| 墨青 | `--c-ink-900…600` | 导航、标题、重色块 | 冷调但偏暗，比纯黑柔和 |
| 青绿 | `--c-teal-700…050` | 主色梯度 | 700 用于 hover，050 用于浅底 |
| 琥珀 | `--c-amber-600/500/100` | 警示 | 只做「需要注意」 |
| 珊瑚 | `--c-coral-600/500/100` | 危险 | 破坏性操作 |
| 暖纸 | `--c-paper-050…400` | 背景梯度 | 050 最亮（卡片面），400 最深 |
| 文字 | `--c-text-900…300` | 文字梯度 | 900 标题，500 正文，400 次要 |

**梯度必须连续。** 不要只有 `--c-teal-600` 和 `--c-teal-050`，中间缺档位时一定会有人写 `#4f9d95` 这种一次性颜色。

---

## 第 2 层：语义令牌

### 背景

| 变量 | 值 | 用在哪 |
| --- | --- | --- |
| `--app-bg` | `paper-200` | 页面底 |
| `--app-bg-deep` | `paper-300` | 下沉区域（代码块、禁用区） |
| `--app-surface` | `paper-050` | 卡片、弹层、输入框 |
| `--app-surface-2` | `paper-100` | 卡片内的次级面、表头 |

### 文字

| 变量 | 对比度（对 paper-050） | 用在哪 |
| --- | --- | --- |
| `--app-text` | ≈ 14.8:1 | 标题、强调 |
| `--app-text-sub` | ≈ 8.1:1 | 正文 |
| `--app-text-muted` | ≈ 5.6:1 | 次要说明、时间戳 |
| `--app-text-inverse` | — | 深色底上的文字 |

> `--app-text-muted` 只用于**非关键信息**。正文用它会掉到 AA 边缘，小字号下不合格。

### 品牌与提示

| 变量 | 用在哪 |
| --- | --- |
| `--app-primary` | 主按钮、选中态、链接、进度 |
| `--app-primary-dark` | hover、按下 |
| `--app-primary-soft` | 选中行底色、标签底 |
| `--app-accent` | 高亮装饰（不用大面积） |
| `--app-warn` / `--app-warn-soft` | 警告 |
| `--app-danger` / `--app-danger-soft` | 危险操作 |
| `--app-success` / `--app-success-soft` | 成功 |

### 描边

| 变量 | 值 | 用在哪 |
| --- | --- | --- |
| `--app-border` | 9% 墨青 | 卡片边、分割线 |
| `--app-border-strong` | 16% 墨青 | 输入框、hover |
| `--app-border-focus` | 45% 主色 | 聚焦环 |

**为什么用半透明而不是实色灰**：实色灰在暖底上会发脏，半透明能透出底色，看起来更「纸」。

---

## 第 3 层：页面主题

```css
[data-page='alert'] {
  --page-accent: #d95563;
  --page-accent-light: #f6b3a0;
  --page-accent-soft: rgba(217, 85, 99, 0.1);
  --page-accent-border: rgba(217, 85, 99, 0.3);
  --page-glow-a: rgba(217, 85, 99, 0.13);
  --page-glow-b: rgba(217, 154, 78, 0.1);
}
```

切换方式（`app-entry.ts` 里已接好）：

```ts
// 路由元信息
{ path: '/alerts', component: Alerts, meta: { theme: 'alert' } }

// router.afterEach 会执行
document.body.dataset.page = 'alert'
```

六个变量必须**成组覆写**，缺一个就会出现「标题是红的、光晕是绿的」这种拼色事故。

---

## 换肤流程

给一个品牌换色，只需要 5 步：

1. **定主色**：挑一个，然后生成 7 档梯度（700 / 600 / 500 / 400 / 200 / 100 / 050）。
   工具：`https://tailwindcss.com/colors` 或 OKLCH 插值。
2. **定底色**：冷灰 or 暖纸。定完不要混用 —— 冷底 + 暖纸卡片是最常见的脏感来源。
3. **定提示色**：2 个（warn / danger），不要 3 个以上。
4. **改第 1 层 + 同步第 2 层映射**。
5. **检查对比度**：`--app-text` 对 `--app-surface` ≥ 7:1，`--app-text-sub` ≥ 4.5:1，`--app-text-muted` ≥ 4.5:1（小字号）。
   用 `a11y-check.mjs` 验证，别靠肉眼。

---

## Element Plus 映射

不改这一组，组件库会和设计系统打架 —— 这是「装了 Element Plus 的项目看起来就是不像自己」的根因。

| 组件库变量 | 映射到 |
| --- | --- |
| `--el-color-primary` | `--app-primary` |
| `--el-color-primary-light-3/5/7/8/9` | 主色梯度 |
| `--el-color-primary-dark-2` | `--app-primary-dark` |
| `--el-border-radius-base` | `--app-radius-sm` |
| `--el-border-color` | `rgba(16,39,36,0.12)` |
| `--el-fill-color-blank` | `--app-surface` |
| `--el-bg-color` | `--app-surface` |
| `--el-text-color-primary` | `--app-text` |
| `--el-text-color-regular` | `--c-text-700` |
| `--el-font-family` | `--app-font` |

---

## 深色模式

不是把颜色取反。三条原则：

1. **底色用「暖炭」不是纯黑**：纯黑 + 彩色文字会产生强烈的色彩振动（chromostereopsis）。
2. **主色提亮一档**：`#0f766e` 在深底上会糊，换成 `#2bb3a6`。
3. **阴影减弱、描边增强**：深底上阴影几乎看不见，靠 1px 浅色描边区分层级。

```css
@media (prefers-color-scheme: dark) {
  :root {
    --c-paper-050: #14100d;   /* 暖炭，不是 #000 */
    --c-teal-600: #2bb3a6;    /* 提亮 */
    --app-border: rgba(236, 231, 219, 0.1);
  }
}
```

需要手动切换时加 `.theme-dark` 类并设 `color-scheme: dark`（让滚动条、表单控件也变暗）。

---

## 自检

```bash
# 裸 hex 数量（应为 0，令牌文件除外）
grep -rn "#[0-9a-fA-F]\{3,6\}\b" src/styles/ | grep -v "tokens.css"

# 是否还有硬编码 px 间距
grep -rn "padding:\s*[0-9]\+px" src/views/ | head
```

或直接：

```bash
python scripts/audit_ui.py --root ./web --only 01
```