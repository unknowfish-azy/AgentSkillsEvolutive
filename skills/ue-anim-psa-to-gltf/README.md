# ue-anim-psa-to-gltf

> 分支：`skill/ue-anim-psa-to-gltf` ｜ 版本：v0.1.0 ｜ 状态：beta ｜ 领域：game/asset

把 CUE4Parse 导出的 ActorX .psa 动画缝进 .glb 网格，产出可直接在引擎/Blender/three.js 里播放的带动画 glTF。当手上有 UE pak 导出的 .glb（无动画）+ .…

## 它解决什么

把 CUE4Parse 导出的 ActorX .psa 动画缝进 .glb 网格，产出可直接在引擎/Blender/three.js 里播放的带动画 glTF。当手上有 UE pak 导出的 .glb（无动画）+ .psa/.ueanim（动画分离产物），需要合成带动画模型、或发现 PSA 骨骼与 GLB 关节对不上（位姿差 100 倍、旋转完全不对）时使用。含金量最高的是 UE(cm, Z-up) → glTF(m, Y-up) 的换算公式与 MIRROR_MESH 还原。

## 输入 / 输出

| | 内容 |
| --- | --- |
| 输入 | glb-mesh, psa/ueanim |
| 输出 | animated-glb |
| 入口 | `SKILL.md` |

## 什么时候用

- 当手上有 UE pak 导出的 .glb（无动画）+ .psa/.ueanim（动画分离产物），需要合成带动画模型、或发现 PSA 骨骼与 GLB 关节对不上（位姿差 100 倍、旋转完全不对）时使用。

## 什么时候不要用

- 骨骼命名完全不匹配的资产
- 无 PSA 源文件

## 关键约束

- unknown 优先：证据不足就输出 unknown / unverifiable，不猜、不补、不四舍五入。
- 证据可追溯：每条结论写清来源、时间、模型/版本与置信度口径，分数不得写成校准概率。
- 不覆盖原始资产：原始文件只读，新产物写独立运行目录。
- 演示不等于真实：演示数据、模拟帧、未接真机的部分必须保留标识。

## 来源与进化

- 原始来源：WorkBuddy 用户技能库（本地入库，未 vendored 外部版权数据）
- 入库路径已脱敏，剔除二进制、缓存与大于 1 MB 的产物；大文件只保留指针。
- 完整做法与脚本见分支 `skill/ue-anim-psa-to-gltf` 内的 `SKILL.md`。

## 进化记录

| 日期 | 版本 | 变更 |
| --- | --- | --- |
| 2026-12-16 | 0.1.0 | 从本地技能资产登记入库，建立分支与契约卡 |
