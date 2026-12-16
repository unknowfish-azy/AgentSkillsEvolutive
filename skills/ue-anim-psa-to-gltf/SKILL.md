---
name: ue-anim-psa-to-gltf
description: 把 CUE4Parse 导出的 ActorX .psa 动画缝进 .glb 网格，产出可直接在引擎/Blender/three.js 里播放的带动画 glTF。当手上有 UE pak 导出的 .glb（无动画）+ .psa/.ueanim（动画分离产物），需要合成带动画模型、或发现 PSA 骨骼与 GLB 关节对不上（位姿差 100 倍、旋转完全不对）时使用。含金量最高的是 UE(cm, Z-up) → glTF(m, Y-up) 的换算公式与 MIRROR_MESH 还原。
agent_created: true
version: 0.1.0
status: beta
---

# ActorX PSA → glTF 动画缝合

## Overview

CUE4Parse 的导出把网格（`.glb`）和动画（`.psa` / `.ueanim`）分成两条会话输出，
网格里 `animations=0`。要得到能播放的模型必须自己缝。

难点不在格式解析，而在**坐标系**：PSA 是 UE 原始空间，GLB 是 glTF 空间，
直接套用会让骨骼飞掉（实测参考位姿 ΔT=6.9、ΔR=1.414）。

## 先读写出端，不要猜格式

`CUE4Parse-Conversion/Writers/ActorX/ActorXAnim.cs` 是权威。要点：

- 块顺序固定：**ANIMHEAD（无 body）→ BONENAMES → ANIMINFO → ANIMKEYS → SCALEKEYS**
  （KEYS 块名是 `ANIMKEYS` 不是 `RAWKEYS`；ANIMHEAD 的 DataSize=0，
  别因为读到 0 就以为文件坏了提前 break）
- 块头 = `ChunkID[20] + TypeFlag(int) + DataSize(int) + DataCount(int)`，共 32 字节
- `FNamedBoneBinary` = Name[64] + Flags + NumChildren + ParentIndex + VJointPosPsk(44) = **120** 字节
- `AnimInfoBinary` = Name[64] + Group[64] + 10 个字段 = **160** 字节
  （KeyReduction / TrackTime / AnimRate 是 **float**，别当 int 读）
- `VQuatAnimKey` = Position(3f) + Orientation(4f) + Time(1f) = **32** 字节
- **ANIMKEYS 是帧优先**：`for frame: for bone`，不是骨骼优先

## 坐标系换算（本技能的核心，实测反推）

```python
# 1) 先撤销写出端的 MIRROR_MESH（三个操作都是对合运算，再施加一次即可）
quat = (qx, -qy, qz, qw if bone_index != 0 else -qw)   # 源码：Y*=-1; bone0 的 W*=-1
pos  = (px, -py, pz)                                   # 源码：position.Y *= -1

# 2) UE(cm, Z-up) -> glTF(m, Y-up)
pos_glb  = (pos[0] * 0.01, pos[2] * 0.01, pos[1] * 0.01)
quat_glb = (quat[0], quat[2], quat[1], -quat[3])
```

**必须验证**：把 BONENAMES 里的参考位姿按上面换算后，与 GLB 节点的
`translation` / `rotation` 逐骨比对，应当得到 **maxDelta = 0.000000**。
（`q` 与 `-q` 等价，比较时取 `min(|a-b|, |a+b|)`）。
这一步过了，动画基本就不会错；没过就别往下走。

## 骨骼匹配

按**名字**映射 PSA bone → GLB node（`node.name`），不要按索引。
先统计 overlap：本次 `123.glb` 427 关节与 PSA 427 骨骼**完全重合**，
而 `DunDun_SkeletonMesh.glb` 只有 272/427（是子集）→ 选前者。
GLB 里可能有非骨骼的 `*_geo` 节点，属于 glb-only，忽略即可。

## 写 glTF 的三个坑

1. **`min`/`max` 恒为数组**，SCALAR 也要写成 `[v]`。写成裸数字时
   pygltflib 直接 `TypeError: 'float' object is not iterable`，
   而自己写的校验器很容易放过。
2. **多个 accessor 可共用一个 bufferView**（本次时间轴被 300+ sampler 共用），
   别按"accessor 大小 == bufferView 大小"做校验；有 `byteStride` 时
   需求长度 = `(count-1)*stride + 组件字节数`。
   同理索引 accessor 是 uint16(5123)，别断言全是 float。
3. **动画 sampler 的 input accessor 必须有 min/max**，否则严格校验器不认。

## 减体积

绝大多数骨骼的轨道是常量（等于静止位姿）。逐骨判断"是否变化 / 是否偏离节点静止值"，
只写真正会动的轨道。本次 427 骨 × 6 动画：846 → 约 350 通道/动画，
产物 14.9MB → 10MB。

## 贴图（可选但强烈建议）

CUE4Parse 导出的 GLB `images=0 / textures=0`，贴图是单独的 PNG + 材质 JSON。
材质名形如 `hair_002 / body_002 / eye_002 / head_002`，按关键字匹配
`dundun_<key>_BaseColor_1001.png` 嵌进去即可。

**注意补材质参数**：源 GLB 的 `pbrMetallicRoughness` 是空的，
metallicFactor 默认 **1.0**，在 three.js 里会渲染成金属黑块。
挂贴图时一并设 `metallicFactor=0 / roughnessFactor=1`。

## 校验（两层，缺一不可）

1. 自写结构校验：GLB magic / 长度一致 / 4 字节对齐 / bufferView 越界 /
   accessor 类型 / channel 目标节点存在 / 时间轴范围。
2. **独立解析器复核**（`pip install pygltflib`）：换一个实现来读，
   能抓出自写校验器的盲区（本次就是它抓到了 min/max 的标量写法错误）。

## 实测结果

`<PROJECTS>\GMTalker\model\gltf\animated\DunDun_animated.glb`，11.9MB：
6 个动画（daijidonghua / dazhaohu / shuohua01~04），各约 350 通道、
100~101 帧 @25.25fps ≈ 3.92~3.96s；427 骨骼蒙皮 + 4 张 BaseColor 贴图 + 149 morph target。
已同步到 `gmtalker-viewer/public/model/`，其 `main.js` 的 MODEL_URL 支持 `?model=` 覆盖。
生成器：`tools/_gm_psa_to_gltf.py`。

## 拆成单动画文件（推荐）

引擎/Web 侧几乎不会用"一个 GLB 塞 6 个动画"，拆开后每个文件 `animations=1`。
生成器：`tools/_gm_split_anim.py split`。

做法不是简单改 `animations` 数组（那样每个文件仍是全量 11.9MB），
而是**按保留集重建 buffer**：

1. 收集要留的 accessor：mesh 的 `attributes` + **`targets`** + `indices`、
   skin 的 `inverseBindMatrices`、目标动画 sampler 的 `input`/`output`
2. 由 accessor 反查 bufferView，别忘了 `images[].bufferView`（贴图是走 bufferView 的）
3. 复制字节到新 buffer（每段 4 字节对齐），重建 bufferView/accessor/mesh/skin/image/animation 的索引映射
4. 输出 `DunDun_base.glb`（无动画）+ `DunDun_<clip>.glb`

实测 11.9MB → base 4.78MB + 6×5.37MB，单文件体积降 55%，且互不牵连。

## 口型 BlendShape 驱动

149 个 morph 里藏着**三套**可直接用的口型体系（用 `mesh.extras.targetNames` 读，
**不在** `primitive.extras` 上）：

- **74–89 音素位**：`aa E ahh_M oh ou ih RR www_M SS FF TH PP CH EH KK nn`
- **97–148 完整 52 个 ARKit 兼容名**：`jawOpen mouthFunnel mouthPucker … tongueOut`
- **38–73 FACS 风格**：`lip_*` / `mouth_*` 的左右分区控制

驱动方式：给带 `mesh` 的节点加 `weights`（glTF 要求可动画的 weights 必须显式声明，
长度 = target 数），再写 `channel.target = {node, path:'weights'}`，
output 是 `帧数 × 149` 的 float 数组。
生成器：`tools/_gm_lipsync.py`（`demo` / `build <timeline.json> <out.glb>`）。

**踩坑**：音素表用 ARPAbet 码（`UW/OW/N/K`），但简写（`ou/nn/KK`）查不到会**静默丢帧**——
必须加一层"查不到就当它是 morph 名直接用"的回退，并在结尾打印"实际驱动到的 morph"自检。
音素内部要做 attack/hold/release 三段，方波式的权重切换看着很机械。
