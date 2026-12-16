# 飞书文档原文摘录（相关章节）

🚀 做第一个网站
装好 Skill 后，直接告诉 AI 网站讲什么。好的需求要说清主题、品牌名和可以写进页面的事实：
用 cinematic-scroll-story 给我的咖啡烘焙店「早一点」做个网站。
 事实：每周二烘豆，生豆来自云南两个庄园，两天内发货。
 中文标题，5 个章节。
更多例子：
暂时无法在飞书文档外展示此内容
AI 会复制模板、写好章节并检查页面。如果它能生图或调用 Blender，可以让它做得更立体。
✏️ 自己动手改
页面内容全部来自一个文件：assets/template/theme.js。用任意文本编辑器打开，改文字，保存，刷新浏览器。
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
所有字段说明见仓库 references/design-spec.md。页面变空白，多半是漏了逗号或引号，按 F12 看 Console 里的报错。
