# cinematic-scroll-story

[English](README.md) · **简体中文**

[![License: MIT](https://img.shields.io/badge/license-MIT-24292f?style=flat)](LICENSE)
![No build step](https://img.shields.io/badge/%E6%9E%84%E5%BB%BA%E6%AD%A5%E9%AA%A4-%E6%97%A0-24292f?style=flat)
![Dependencies: 0](https://img.shields.io/badge/%E4%BE%9D%E8%B5%96-0-24292f?style=flat)

一个 **AI Skill** 加一套开箱即用的网页模板，用来做**电影感的滚动叙事网站**：每滚动一次，镜头推进到下一个场景，超大标题在画面上拼合出现，角落的读数（时间、深度、海拔、年份）跟着变化。主题任选，AI 助手负责写内容，特效由模板完成。

> **想省事？** 直接告诉你的 AI 助手：`根据 https://github.com/lichuanjie31-prog/cinematic-scroll-story/tree/main 安装这个 skill`

**▶ 在线演示，点开即看：** [大漠](https://lichuanjie31-prog.github.io/cinematic-scroll-story/?theme=desert) · [森林](https://lichuanjie31-prog.github.io/cinematic-scroll-story/?theme=forest) · [深海](https://lichuanjie31-prog.github.io/cinematic-scroll-story/) · [茶山](https://lichuanjie31-prog.github.io/cinematic-scroll-story/?theme=tea)

![滚动浏览大漠主题](docs/demo.webp)

<table>
  <tr>
    <td width="50%"><img src="docs/oasis.jpg" alt="分层视差章节：沙漠绿洲" /></td>
    <td width="50%"><img src="docs/mural.jpg" alt="安静章节：一束光照在洞窟壁画上" /></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/stars.jpg" alt="3D 章节：驼队上空的星轨" /></td>
    <td width="50%"><img src="docs/wipe.jpg" alt="两章之间的蜂巢切割转场" /></td>
  </tr>
</table>

![森林主题首屏](docs/forest.jpg)

## 目录

- [两分钟看到效果](#两分钟看到效果)
- [装进你的 AI 助手](#装进你的-ai-助手)
- [做第一个网站](#做第一个网站)
- [自己动手改](#自己动手改)
- [三档立体感](#三档立体感)
- [发布上线](#发布上线)
- [常见问题](#常见问题)

## 两分钟看到效果

不需要会编程。

1. 点本页上方绿色的 **Code** 按钮，选 **Download ZIP**。
2. 解压。
3. 打开 `assets/template` 文件夹，双击 `index.html`。

现在看到的是深海示例。用滚轮或方向键翻页。

**想看大漠和森林示例**，需要开一个本地小服务器，因为浏览器不允许直接从硬盘读取图片和视频。先安装 [Python](https://www.python.org/downloads/)（Windows 安装时勾选 *Add Python to PATH*），在 `assets/template` 文件夹**里面**打开终端，运行：

```bash
python -m http.server 8000
```

macOS 或 Linux 把 `python` 换成 `python3`。终端不要关，用浏览器打开：

| 地址 | 主题 | 能看到什么 |
|---|---|---|
| http://localhost:8000?theme=desert | 大漠 | 三段 3D 运镜 + 分层章节 |
| http://localhost:8000?theme=forest | 森林 | 3D 首屏 + 分层章节 |
| http://localhost:8000 | 深海 | 纯 2D，不用任何图片 |
| http://localhost:8000?theme=tea | 中文茶山 | 纯 2D，中文排版 |

看完在终端按 `Ctrl + C` 关闭服务器。

> **小技巧：** Windows 下打开 `assets/template` 文件夹，在地址栏输入 `cmd` 回车，终端就直接开在正确的位置。

## 装进你的 AI 助手

*Skill* 就是一个说明文件夹，AI 编程助手动手前会先读它。装好后，直接开口要网站就行。

### 最省事：让 AI 自己装

把下面这句话发给 Codex、Claude Code、DeepSeek 或你在用的其他模型：

```text
根据 https://github.com/lichuanjie31-prog/cinematic-scroll-story/tree/main 安装这个 skill
```

前提是这个助手能在你电脑上运行命令、写文件（Claude Code、Codex、Cursor 这类工具，里面接 DeepSeek 或其他模型都可以）。纯网页聊天窗口装不了任何东西，请看下面「只能聊天的模型」的用法。

### 或者自己动手装

装了 [Node.js](https://nodejs.org/) 的话，一行搞定：

```bash
npx skills add https://github.com/lichuanjie31-prog/cinematic-scroll-story
```

按提示选择要装给哪些助手，装完新开一个会话。

<details>
<summary><b>Claude Code（手动安装）</b></summary>

macOS / Linux：

```bash
git clone https://github.com/lichuanjie31-prog/cinematic-scroll-story.git ~/.claude/skills/cinematic-scroll-story
```

Windows（PowerShell）：

```powershell
git clone https://github.com/lichuanjie31-prog/cinematic-scroll-story.git "$env:USERPROFILE\.claude\skills\cinematic-scroll-story"
```

没装 `git`？下载 ZIP，解压到上面的 `skills` 文件夹里，并把文件夹改名为 `cinematic-scroll-story`。

</details>

<details>
<summary><b>Codex（手动安装）</b></summary>

```bash
git clone https://github.com/lichuanjie31-prog/cinematic-scroll-story.git ~/.codex/skills/cinematic-scroll-story
```

Windows（PowerShell）把目标路径换成 `"$env:USERPROFILE\.codex\skills\cinematic-scroll-story"`。

</details>

<details>
<summary><b>Cursor 或其他能读文件的 agent</b></summary>

把整个文件夹放进你的项目，提需求时先说一句：

> 先读 `cinematic-scroll-story/SKILL.md`，再帮我做一个关于……的网站。

</details>

<details>
<summary><b>只能聊天、不能读文件的模型</b></summary>

打开 [PROMPT.md](PROMPT.md)，填上你的主题，连同它指定的示例文件一起发给模型。模型会返回一份 `theme.js`，用它覆盖 `assets/template/theme.js`，刷新页面即可。

</details>

## 做第一个网站

告诉 AI 网站讲什么。好的需求要说清主题、品牌名和可以写进页面的事实：

> 用 cinematic-scroll-story 给我的咖啡烘焙店「早一点」做个网站。
> 事实：每周二烘豆，生豆来自云南两个庄园，两天内发货。
> 中文标题，5 个章节。

更多例子：

| 你想做 | 可以这样说 | 角落读数跟着 |
|---|---|---|
| 茶叶品牌 | 「一座茶山，从清晨采摘到晚上那杯茶」 | 时间 |
| 海洋公益 | 「从海面一路下潜到海底」 | 深度 |
| 航天项目 | 「从发射台到轨道」 | 海拔 |
| 博物馆 | 「我们的小城，从 1900 年到今天」 | 年份 |

AI 会复制模板、写好章节并检查页面。如果它能生图或调用 Blender，可以让它做得更立体（见下文）。

## 自己动手改

页面上的内容全部来自一个文件：`assets/template/theme.js`。用任意文本编辑器打开，改文字，保存，刷新浏览器。

```js
window.THEME = {
  lang: 'zh',                       // 中文排版
  brand: '早一点',                   // 左上角名称
  accent: '#ffd27a',                // 标题颜色
  hud: { format: 'time' },          // 角落读数
  chapters: [
    {
      title: ['周二', '烘豆'],        // 一项一行，中文每行 2–4 个字
      body: '一小段话。',
      layout: 'hero',                // hero | left | center | right | stack
      hud: '06:30',
      transition: 'cells',           // cells 蜂巢 | occlude 遮挡 | fade 淡出 | sand 沙暴 | rise 升空 | dive 穿越
      scene: { kind: 'landscape', colors: ['#2b2c3c', '#c98f55', '#3a1d0a'] }
    }
    // 在这里再加 3–5 章
  ]
};
```

所有字段的说明见 [references/design-spec.md](references/design-spec.md)。如果页面变成空白，多半是漏了逗号或引号，按 `F12` 看 *Console*（控制台）里的报错。

## 三档立体感

同一个网站里，不同章节可以用不同档位。

| 档位 | 需要什么 | 效果 | 做法 |
|---|---|---|---|
| **2D** | 什么都不用 | 代码绘制的动态场景 | 改 `theme.js` |
| **2.5D** | 任意 AI 生图工具 | 远、中、近三层画面以不同速度移动 | [asset-prompts.md](references/asset-prompts.md) |
| **3D** | [Blender](https://www.blender.org/) 和 [ffmpeg](https://ffmpeg.org/) | 随滚动推进的真实运镜 | [blender-3d.md](references/blender-3d.md) |

3D 章节是预渲染视频，访问者不能自由环视；2.5D 是平面分层移动。

## 发布上线

模板就是普通的 HTML、CSS 和 JavaScript。把 **`assets/template` 里面的内容**上传到 GitHub Pages、Netlify、Vercel、Cloudflare Pages 或任意网站空间即可。

上传前：把你的主题存为 `theme.js`，删掉 `img/` 和 `themes/` 里用不到的示例。大漠和森林的素材比较大（合计约 35 MB）。

## 常见问题

**不会写代码能用吗？**
能。用 AI 助手时只要描述需求；自己改也只需要改 `theme.js` 里的文字。

**免费吗？能用来接单吗？**
免费，代码是 MIT 许可。你自己放进去的图片、视频和文字，要确保有权使用。

**大漠或森林页面是黑的、没有图。**
你是直接双击打开的。按[两分钟看到效果](#两分钟看到效果)启动本地服务器。

**提示找不到 `python`。**
Windows 试试 `py -m http.server 8000`，macOS 用 `python3`；或重装 Python 并勾选 *Add to PATH*。

**改了没变化。**
强制刷新：Windows 按 `Ctrl + F5`，macOS 按 `Cmd + Shift + R`。

**手机能看吗？**
能，支持触屏滑动。竖屏会裁掉场景两侧，请自己检查一遍。开启了「减少动态效果」的访问者会看到普通滚动页面。Safari 和真机测试还很少，遇到问题请[提 issue](https://github.com/lichuanjie31-prog/cinematic-scroll-story/issues)。

**能做其他语言吗？**
能，改主题里的 `lang`。中文有专门的标题间距（参考茶山示例）。

## 文件夹里有什么

| 路径 | 用途 |
|---|---|
| `SKILL.md` | AI 阅读的说明 |
| `PROMPT.md` | 给聊天型模型的版本 |
| `assets/template/` | 网站本体，含四个示例主题 |
| `references/` | 设计参数、生图提示词、Blender 指南 |
| `scripts/` | 渲染示例运镜的 Blender 脚本 |
| `docs/` | 本页用的截图 |

## 致谢与版权

版式与节奏的灵感来自 [ibiCash 官网](https://www.ibi.cash/)（[CSS Design Awards 页面](https://www.cssdesignawards.com/sites/ibicash/47424/)，署名：Glenn Catteeuw、darkroom.engineering、Paul Guilhem Repaux、Kurt Drubbel、Romain Rope）。本项目代码与示例文案均为独立编写，不包含该网站的代码、素材或文字，与原团队无任何关联。请不要用本模板仿冒他人的品牌。

森林和大漠示例的图片及骆驼素材由 OpenAI 图像生成工具制作，运镜由 `scripts/` 里的脚本在 Blender 中渲染。示例品牌与文案均为虚构。分层工作流参考了 [google-gemini/demolab](https://github.com/google-gemini/demolab) 的 `nano-banana-parallax`（Apache-2.0，未包含其代码）。字体来自 Google Fonts：Inter Tight、IBM Plex Mono（OFL 许可）。

## License

[MIT](LICENSE)
