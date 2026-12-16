---
name: cinematic-static-publish
description: 把叙事站静态目录发布到 GitHub Pages / Netlify / Vercel / Cloudflare Pages，并清理示例素材与核对许可。
version: 0.1.0
status: beta
---

# Cinematic Static Publish

> 版本 v0.1.0 ｜ 分支 `skill/cinematic-static-publish` ｜ 来源：飞书文档「🌐 发布上线 / ⚠️ 注意」

把零依赖叙事站目录发布到静态托管，并在上线前完成体积、许可与示例素材清理。

## 什么时候用

- 站点已通过本地预览，需要给客户/公众一个链接。
- 目标是 GitHub Pages / Netlify / Vercel / Cloudflare Pages 或任意静态空间。

## 什么时候不要用

- 需要服务端渲染、数据库或用户鉴权的应用。
- 站点里还有未授权的图片、视频或文字。

## 发布前清单

1. 把最终主题保存为 `assets/template/theme.js`。
2. 删除 `img/` 与 `themes/` 中未使用的示例（大漠 + 森林合计约 35 MB）。
3. 核对所有图片/视频/文字的权利：示例素材由 AI 生成、品牌与文案均为虚构，不得挪作真实商用。
4. 不仿冒他人品牌；版式灵感来自 ibiCash，但代码与文案独立编写。
5. 在目标平台建站，上传 `assets/template` **里面的内容**（不是整个仓库）。

## 平台映射

| 平台 | 产物 | 验证 |
| --- | --- | --- |
| GitHub Pages | `gh-pages` 分支或 `docs/` 目录 | 访问 `https://<user>.github.io/<repo>/` |
| Netlify / Vercel / Cloudflare Pages | 静态目录直连 | 检查构建日志为空、首页可访问 |

## 上线后自检

- 首页、每个主题参数、移动端各打开一次。
- 滚动推进、标题拼合、HUD 变化、转场连续。
- 记录线上 URL、发布 commit、素材许可说明与未使用素材的删除清单。

## 铁律

- 不上传密钥、token 或本机绝对路径。
- 不把演示数据包装成真实能力；保留 DEMO 标识。
- 发布失败时返回 `not_run` + 缺失清单，不静默降级。
