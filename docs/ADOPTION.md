# ADOPTION — 给 Agent / 模型的调用契约

这份文档面向**要调用本仓库技能的模型或自动化流程**。读完你应该能独立选对技能、跑对命令、交对产物。

---

## 1. 读取顺序（必须遵守）

1. `README.md` — 拿到全局目录与分支映射。
2. `skills.json` — 拿到机器可读的 `input_formats` / `output_formats` / `entrypoint`。
3. `skills/<name>/README.md` — 拿到这个技能的能力边界与已知坑。
4. 切到对应分支读 `skills/<name>/SKILL.md` — 拿到可执行命令。

不要跳过第 3 步直接跑脚本：每个技能都有明确的「不适用场景」，格式对不上时正确做法是**拒绝执行并说明原因**，而不是硬跑。

---

## 2. 选择规则

按 `skills.json` 的 `input_formats` 做**格式匹配**，不做语义猜测。当前目录共 41 个技能，覆盖逆向/安全、情报采集、浏览器验证、设计/UI、Web 账号与前端、游戏资产、ML 工具链、生活决策、NBA CV 证据等领域：

- 输入是分镜 JSON + 录屏 / 静帧 → `demo-video-director`
- 输入是比赛视频 / 帧目录 / LabelMe / pose17 / tracks / 训练脚本 → `nba-cv-pipeline`
- 输入是 Java / Kotlin / SQL / TS / Vue，且涉及注册、登录、权限、管理后台 → `web-auth-admin-kit`
- 输入是 Vue / TS / CSS / HTML，且涉及前端设计、响应式、移动端、无障碍、前端部署 → `frontend-design-system`
- 输入是本地仓库 / 社区文章 / 公开视频元数据 → 查 `intel.harvest` 域的 scout / hunter 类技能
- 输入是 APK / DEX / SO / 二进制 / 授权研究目标 → 查 `security.reverse` 域技能，并先确认授权范围
- 输入是 Vite 前端 / Playwright / 浏览器 → 查 `dev.browser` 域技能
- 输入是模型配置 / diff / 多设备融合基线 → 查 `ml.tooling` 域技能
- 以上都不匹配 → 输出「无匹配技能」并列出已有技能的输入格式，不要自行拼命令

命中多个技能时，按 `skills.json` 的 `domain` 与 `not_for` 二次筛选；`not_for` 命中即拒绝执行并说明原因。

一个任务可能同时命中两个技能（例如「先剪一条演示片，再分析其中球员」）。此时**按顺序串行**：先做视频产出，再对成片做证据分析，两次运行目录分开，不要共用 `raw/` 或 `runs/`。

Web 项目里 `web-auth-admin-kit` 与 `frontend-design-system` 常同时命中（后端账号体系 + 前端界面）。此时**分层落地**：先用 `#40` 把后端接口、迁移与审计跑通并通过 `audit_auth.py --strict`，再用 `#41` 接前端令牌与路由守卫。两侧共享契约是「响应字段名」与「错误码」，以 `web-auth-admin-kit` 的 `references/api-contract.md` 为准，不要两边各写一套。

---

## 3. 调用方式

所有技能的分支内路径一致：

```bash
git fetch origin skill/<name>:skill/<name>
git checkout skill/<name>
cd skills/<name>
cat SKILL.md
```

脚本按 `SKILL.md` 里的命令行调用，工作目录由 `--storyboard` / `--out` / `--root` 等参数显式指定。**不要把工作目录写死在脚本里**，也不要在仓库内直接产出大文件（视频、权重、抽帧）。

推荐产物落盘：

```text
<你的工作目录>/
├── storyboard.json / dataset.yaml / job.json   # 输入
├── runs/<run-id>/                              # 本次运行全部产物
└── README-run.md                               # 本次运行的参数与结论摘要
```

---

## 4. 返回给上层的内容

每次调用结束，向上层返回这五项，缺一不可：

| 项 | 内容 |
| --- | --- |
| `status` | `ok` / `partial` / `failed` / `not_run` |
| `artifacts` | 产物绝对路径列表（成片、报告、jsonl） |
| `evidence` | 关键证据指针：视频 SHA、帧号、时间戳、模型版本 |
| `uncertain` | 所有 `unknown` / `unverifiable` / `review_queue` 条数 |
| `caveats` | 已知局限（未接真机、小样本、未校准分数等） |

`not_run` 是合法返回：缺少稳定 track_id、缺少模型权重、缺 ffmpeg 时，正确行为是报 `not_run` 并说明缺什么，而不是造一个看起来能用的结果。

---

## 5. 禁止事项

- 不把模型输出分数写成概率或准确率。统一命名 `evidence_score` / `confidence`，并注明未校准。
- 不用文件序号伪造轨迹，不用外观臆测姓名，不把球衣颜色当唯一身份。
- 不覆盖原始视频、帧、标注、权重；所有新产物写独立运行目录。
- 不把演示数据、模拟帧、未接真机的流程包装成真实能力；必须保留 `DEMO` / `REHEARSAL` / `模拟帧` / `未接引擎` 标识。
- 不在没有真人抽检记录的情况下把身份标为 `confirmed`。

---

## 6. 失败处理

| 现象 | 处理 |
| --- | --- |
| 分支不存在 | 回 `README.md` 查最新分支名，不要自建同名分支 |
| 缺依赖（ffmpeg / dotnet / 权重） | 返回 `not_run` + 缺失清单，不静默降级 |
| 脚本报参数错 | 读 `SKILL.md` 的参数字段表，不要猜参数 |
| 输出 `review_queue` 很大 | 如实上报条数，不要自行过滤成「已通过」 |
| 结果与预期不符 | 先查 `run-manifest` 与 `render-report`，再改参数重跑；不要手改产物 |

---

## 7. 版本对齐

调用时记录三个版本，写进你的运行记录：

- 技能版本：`skills.json` 里该技能的 `version`
- 分支 commit：`git rev-parse --short HEAD`
- 外部依赖版本：ffmpeg、python、模型权重哈希

技能升级后行为可能变化，版本三者不齐的运行记录无法复现。