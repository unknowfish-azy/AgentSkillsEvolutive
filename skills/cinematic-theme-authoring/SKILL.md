---
name: cinematic-theme-authoring
description: 编写或修改 cinematic-scroll-story 的 theme.js：章节、标题、HUD、布局、转场、场景配色与中文排版。
version: 0.1.0
status: beta
---

# Cinematic Theme Authoring

> 版本 v0.1.0 ｜ 分支 `skill/cinematic-theme-authoring` ｜ 来源：飞书文档「🚀 做第一个网站 / ✏️ 自己动手改」

`theme.js` 是电影感叙事站的唯一事实来源。这个技能负责把用户主题写成可运行的章节数据，而不是改引擎。

## 什么时候用

- 写第一版主题，或改文案、章节顺序、标题、角落读数、转场与配色。
- 需要中文标题排版（每行 2–4 字）或多语言 `lang`。

## 什么时候不要用

- 改 `engine.js` / `style.css` 的底层行为。
- 生成 3D 镜头或分层素材（交给 `cinematic-depth-planner`）。
- 没有事实依据时替品牌编造数据。

## 字段速查

| 字段 | 含义 | 约束 |
| --- | --- | --- |
| `lang` | 语言 | `zh` 时中文标题有特殊间距 |
| `brand` | 左上角品牌名 | 用用户提供的真实名称 |
| `accent` | 标题颜色 | 十六进制色值 |
| `hud.format` | 角落读数 | `time` / `depth` / `altitude` / `year` |
| `chapters[].title` | 超大标题，一项一行 | 中文 2–4 字/行；英文 <11 字母/行 |
| `chapters[].body` | 正文 | 一小段话，不堆长文 |
| `chapters[].layout` | 版式 | `hero` / `left` / `center` / `right` / `stack` |
| `chapters[].hud` | 本章读数 | 与 `hud.format` 对应，如 `06:30` |
| `chapters[].transition` | 转场 | `cells` / `occlude` / `fade` / `sand` / `rise` / `dive` |
| `chapters[].scene` | 场景色 | `kind` + 颜色数组 |

## 最小示例

```js
window.THEME = {
  lang: 'zh',
  brand: '早一点',
  accent: '#ffd27a',
  hud: { format: 'time' },
  chapters: [
    {
      title: ['周二', '烘豆'],
      body: '一小段话。',
      layout: 'hero',
      hud: '06:30',
      transition: 'cells',
      scene: { kind: 'landscape', colors: ['#2b2c3c', '#c98f55', '#3a1d0a'] }
    }
    // 再加 3–5 章
  ]
};
```

## 流程

1. 把用户的需求拆成"主题 / 品牌名 / 可用事实 / 语言 / 章节数"。
2. 写章节大纲：每章一个视觉动作 + 一句事实，3–5 章起步。
3. 生成或覆盖 `assets/template/theme.js`，保留可运行的 JS 语法。
4. 本地刷新验证；空白页先查 Console 的逗号/引号错误。
5. 输出变更摘要：改了哪些章节、哪些字段、哪些事实来自用户。

## 铁律

- 用户没给的事实标为待确认，不编造。
- 中文标题严格按 2–4 字/行；英文按 <11 字母/行。
- 所有文字改动只落 `theme.js`；不要新建平行配置文件。
- 演示品牌与虚构文案必须标明，避免仿冒真实品牌。
