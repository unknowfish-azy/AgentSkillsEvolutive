# 来源与合规 — aimy-skill

- 主来源：https://github.com/Prohao42/aimy-skill，MIT License，Copyright (c) 2026 yangdada863。
- 内嵌来源：`ai-mian/hack-skills`，MIT License，Copyright (c) 2026 VillanCh；原 LICENSE 随目录保留。
- 入库日期：2026-12-19；入库版本：上游 v3.8.1。
- 处理方式：整仓库文本与代码原样登记；`.git` 未入库；未改写上游代码。
- 密钥扫描：发现 6 处 JWT/token 字面量，均为测试夹具或文档示例，不是真实凭据。
- 使用边界：仅限自有资产、靶场或书面授权目标。未授权使用可能违法，责任由使用者承担。
- 本仓库原创的 `SKILL.md` / `README.md` / `skill.json` 使用 MIT；上游内容保留其原许可与署名。

- **本地安全软件拦截**：以下 2 个文件在本机被 Windows Defender 标记为潜在威胁，无法读取/入库，已从本包剔除：
  - `ai-mian/hack-skills/skills/upload-insecure-files/SCENARIOS.md`
  - `tools/file_upload.py`
  如需使用对应功能，请从上游仓库自行获取；本仓库不绕过本机安全策略。
