/* 中文示例主题：一片茶叶的一天（虚构品牌）。打开 index.html?theme=tea 查看。 */
window.THEME = {
  lang: 'zh',
  title: '云上茶事 — 一片叶子的一天',
  brand: '云上茶事',
  accent: '#f2c46d',
  loop: true,
  cta: { label: '进入', href: '#' },
  hint: '向下滚动',
  hud: { format: 'time' },
  chapters: [
    {
      title: ['山中', '有茶'],
      body: '海拔八百米\n雾比太阳先到\n采茶从这里开始',
      layout: 'hero', hud: '06:00', transition: 'occlude',
      scene: { kind: 'landscape', colors: ['#7b8588', '#e3c9a4', '#1d2a17'] }
    },
    {
      title: ['一芽', '一叶'],
      body: '机器认不出清晨的嫩度。采茶人的指尖可以。每一斤干茶，背后是数万次轻轻的提拉。',
      layout: 'left', hud: '09:30', transition: 'cells',
      scene: { kind: 'columns', colors: ['#6f7a62', '#c6c8a8', '#10180c'] }
    },
    {
      title: ['火与', '时间'],
      body: '鲜叶下锅之后，只剩手温与火候。杀青、揉捻、干燥，一步错过，没有重来。',
      layout: 'right', hud: '18:40', transition: 'fade',
      scene: { kind: 'void', colors: ['#0b0705', '#3a1c0c', '#5a2a0e'] }
    },
    {
      title: ['静夜', '回甘'],
      body: '茶要睡一觉。夜里，火气慢慢退去，香气慢慢收拢。天亮之前，不打扰它。',
      layout: 'left', hud: '23:50', transition: 'cells',
      scene: { kind: 'night', colors: ['#050817', '#1b2547', '#05070d'] }
    }
  ]
};
