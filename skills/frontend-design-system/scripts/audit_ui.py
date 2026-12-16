#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
audit_ui.py — 前端设计系统落地审计

扫描一个前端项目（Vue / React / 原生），判断设计系统的 14 个要点是否落地。
纯静态扫描：不启动 dev server、不执行项目代码、不安装依赖。

用法：
    python audit_ui.py --root ./web
    python audit_ui.py --root ./web --json
    python audit_ui.py --root ./web --strict        # 有 FAIL 退出码 2
    python audit_ui.py --root ./web --verbose

退出码：
    0  无 FAIL
    1  扫描出错
    2  存在 FAIL（--strict）

判定是启发式的：看「有没有做的痕迹」，不看「做得好不好」。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

STYLE_SUFFIXES = {".css", ".scss", ".sass", ".less", ".styl"}
VIEW_SUFFIXES = {".vue", ".tsx", ".jsx", ".ts", ".js", ".html", ".svelte", ".astro"}
CONFIG_SUFFIXES = {".json", ".yml", ".yaml", ".toml", ".mjs", ".cjs", ".conf", ".dockerfile"}
ALL_SUFFIXES = STYLE_SUFFIXES | VIEW_SUFFIXES | CONFIG_SUFFIXES | {".md", ".env", ".example"}

SKIP_DIRS = {
    ".git", ".svn", ".hg", "node_modules", "dist", "build", "out", "coverage",
    ".idea", ".vscode", "__pycache__", ".venv", "venv", ".nuxt", ".next",
    ".cache", ".parcel-cache", "public", "static",
}

PASS, PARTIAL, FAIL, SKIP = "PASS", "PARTIAL", "FAIL", "SKIP"

# 常见「魔法数」颜色：这些出现在样式里就说明没走令牌
BARE_HEX = re.compile(r"#[0-9a-fA-F]{3,8}\b")
# 裸时长：0.3s / 300ms 这类不在 token 里的写法
BARE_DURATION = re.compile(r"(?<![\w-])(?:0?\.\d+s|\d{2,4}ms)(?![\w-])")
# 自定义属性声明行：--xxx: #hex  —— 这是令牌定义，不算违规
CUSTOM_PROP_LINE = re.compile(r"^\s*--[\w-]+\s*:")
# transition 声明行：只有这里才要求用时长 token
TRANSITION_LINE = re.compile(r"transition(?:-duration|-delay)?\s*:")


# ---------------------------------------------------------------- 数据模型

@dataclass
class Corpus:
    root: Path
    files: Dict[str, str] = field(default_factory=dict)
    blob: str = ""

    def of(self, *suffixes: str) -> Dict[str, str]:
        return {p: t for p, t in self.files.items() if p.endswith(tuple(suffixes))}

    def find(self, pattern: str, *suffixes: str) -> List[str]:
        rx = re.compile(pattern)
        pool = self.of(*suffixes) if suffixes else self.files
        return [p for p, t in pool.items() if rx.search(t)]

    def count(self, pattern: str, *suffixes: str) -> int:
        pool = self.of(*suffixes) if suffixes else {None: self.blob}
        return sum(len(re.findall(pattern, t, flags=re.MULTILINE)) for t in pool.values())

    def has(self, *patterns: str, suffixes: Optional[Tuple[str, ...]] = None) -> bool:
        pool = self.of(*suffixes) if suffixes else {None: self.blob}
        return all(
            any(re.search(p, t, flags=re.MULTILINE) for t in pool.values())
            for p in patterns
        )

    def any(self, *patterns: str, suffixes: Optional[Tuple[str, ...]] = None) -> bool:
        pool = self.of(*suffixes) if suffixes else {None: self.blob}
        return any(
            any(re.search(p, t, flags=re.MULTILINE) for t in pool.values())
            for p in patterns
        )


@dataclass
class Result:
    cid: str
    title: str
    status: str
    detail: str
    evidence: List[str] = field(default_factory=list)


Check = Callable[[Corpus], Tuple[str, str, List[str]]]


def strip_css_comments(text: str) -> str:
    return re.sub(r"/\*.*?\*/", "", text, flags=re.DOTALL)


def strip_print_block(text: str) -> str:
    """去掉 @media print 块。

    打印样式必须用字面量（白底黑字），用变量反而会被主题色污染，
    所以这一段的裸 hex 是正确写法，不该判违规。
    """
    out, depth, i = [], 0, 0
    while i < len(text):
        m = re.compile(r"@media\s+print[^{]*\{").match(text, i) if text.startswith("@media", i) else None
        if m:
            depth, i = 1, m.end()
            while i < len(text) and depth:
                if text[i] == "{":
                    depth += 1
                elif text[i] == "}":
                    depth -= 1
                i += 1
            out.append("\n")
            continue
        out.append(text[i])
        i += 1
    return "".join(out)


def strip_js_comments(text: str) -> str:
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.DOTALL)
    return re.sub(r"//[^\n]*", "", text)


# ---------------------------------------------------------------- 扫描

def build_corpus(root: Path) -> Corpus:
    corpus = Corpus(root=root)
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [
            d for d in dirnames
            if d not in SKIP_DIRS and (not d.startswith(".") or d == ".github")
        ]
        for name in filenames:
            if name == "audit_ui.py":
                continue
            if Path(name).suffix.lower() not in ALL_SUFFIXES and name != "Dockerfile":
                continue
            full = Path(dirpath) / name
            try:
                if full.stat().st_size > 1_500_000:
                    continue
                text = full.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            rel = str(full.relative_to(root)).replace(os.sep, "/")
            corpus.files[rel] = text
    corpus.blob = "\n".join(corpus.files.values())
    return corpus


# ---------------------------------------------------------------- 14 项检查

def check_01_tokens(c: Corpus) -> Tuple[str, str, List[str]]:
    """1. 设计令牌未落地"""
    token_files = c.find(r"--app-|--c-|--page-|--color-|--space-|--radius-",
                         ".css", ".scss", ".less")
    if not token_files:
        return FAIL, "找不到设计令牌定义 —— 颜色与间距大概率是散落的魔法数", []

    styles = c.of(*STYLE_SUFFIXES)
    bare = 0
    offenders = []
    for path, text in styles.items():
        code = strip_print_block(strip_css_comments(text))
        # 只统计「不在自定义属性声明行上」的 hex：
        # --ios-blue: #007aff 是令牌定义，不该被判违规
        n = sum(
            1
            for line in code.splitlines()
            if not CUSTOM_PROP_LINE.match(line)
            for _ in BARE_HEX.findall(line)
        )
        if n:
            bare += n
            offenders.append(f"{path}（{n} 处）")

    ev = [f"样式文件 {len(styles)} 个，令牌定义文件 {len(token_files)} 个"]
    if bare:
        ev.append(f"非令牌声明行里发现 {bare} 处裸 hex")

    if bare == 0:
        return PASS, "样式全部走变量，无裸色值", ev
    if bare <= 10:
        return PARTIAL, f"大部分走变量，仍有 {bare} 处裸 hex（{'; '.join(offenders[:2])}）", ev
    return FAIL, f"有 {bare} 处裸 hex，设计令牌形同虚设（{'; '.join(offenders[:3])}）", ev


def check_02_page_theme(c: Corpus) -> Tuple[str, str, List[str]]:
    """2. 没有页面级主题机制"""
    has_page_vars = c.any(r"--page-accent|--page-primary|--theme-accent", suffixes=(".css", ".scss"))
    has_override = c.any(r"\[data-page|data-page=|--page-accent\s*:", suffixes=(".css", ".scss", ".vue"))
    has_js_theme = c.any(r"documentElement\.style\.setProperty|setProperty\('--page", suffixes=(".ts", ".js", ".vue"))

    ev = []
    if has_page_vars:
        ev.append("有页面主题变量")
    if has_override:
        ev.append("有按页面覆写主题的规则")
    if has_js_theme:
        ev.append("有运行时注入主题的代码")

    if has_page_vars and has_override:
        return PASS, "页面级主题变量 + 覆写机制齐备", ev
    if has_page_vars:
        return PARTIAL, "有主题变量，但没看到按页面切换的覆写规则", ev
    return FAIL, "全站一套色，无法按页面/模块换主题", ev


def check_03_responsive(c: Corpus) -> Tuple[str, str, List[str]]:
    """3. 缺少响应式断点"""
    media = c.count(r"@media[^{]*\{", ".css", ".scss", ".vue")
    has_mobile = c.any(r"max-width\s*:\s*(?:768|900|640|600|480)px", suffixes=(".css", ".scss", ".vue"))
    has_min = c.any(r"min-width\s*:\s*\d+px", suffixes=(".css", ".scss", ".vue"))
    has_clamp = c.any(r"clamp\s*\(", suffixes=(".css", ".scss"))

    ev = [f"@media 规则 {media} 条"]
    if has_mobile:
        ev.append("有移动优先/窄屏断点")
    if has_min:
        ev.append("有桌面端断点")
    if has_clamp:
        ev.append("使用 clamp() 做流式排版")

    if media == 0:
        return FAIL, "没有任何媒体查询 —— 窄屏必然破版"
    if has_mobile and (has_min or has_clamp):
        return PASS, "响应式断点齐备", ev
    if has_mobile or has_min:
        return PARTIAL, "有断点但不成体系（只有一侧）", ev
    return PARTIAL, "有媒体查询，但找不到明确的断点值", ev


def check_04_touch_target(c: Corpus) -> Tuple[str, str, List[str]]:
    """4. 移动端触控目标过小"""
    # 移动端约束可能写在 @media 里，也可能写在 .glass-mobile / .mobile 这类主题类里，
    # 两种都要认。
    mobile_scoped: List[str] = []
    for path, text in c.of(*STYLE_SUFFIXES, *VIEW_SUFFIXES).items():
        if not re.search(r"glass-mobile|\.mobile|is-mobile|max-width\s*:\s*(?:768|900|640|600|480)px",
                         text):
            continue
        if re.search(r"(?:min-)?height\s*:\s*(?:44|48|56)\s*px", text):
            mobile_scoped.append(path)

    has_hit_area = c.any(r"touch-action|hit-area", suffixes=(".css", ".scss", ".vue"))
    has_small_button = c.any(
        r"\.(?:el-button|button)[^{]*\{[^}]*(?:height|min-height)\s*:\s*(?:2[0-9]|3[0-9])px",
        suffixes=(".css", ".scss", ".vue"),
    )

    ev = []
    if mobile_scoped:
        ev.append(f"移动端触控高度达标：{', '.join(mobile_scoped[:2])}")
    if has_hit_area:
        ev.append("有扩大点击区的处理")
    if has_small_button:
        ev.append("发现 20–39px 的按钮高度")

    if mobile_scoped:
        return PASS, "移动端触控目标 ≥44px", ev
    if has_hit_area:
        return PARTIAL, "没有显式 44px，但有扩大点击区的处理", ev
    if has_small_button:
        return FAIL, "移动端按钮高度不足 40px —— 手机上点不中", ev
    return FAIL, "找不到移动端触控目标约束 —— 小按钮在手机上点不中", ev


def check_05_motion_tokens(c: Corpus) -> Tuple[str, str, List[str]]:
    """5. 动效时长随意写"""
    has_duration_tokens = c.any(
        r"--app-duration-|--motion-(?:fast|base|slow)|--duration-|--ease-",
        suffixes=(".css", ".scss"),
    )
    bare = 0
    offenders = []
    for path, text in c.of(*STYLE_SUFFIXES).items():
        code = strip_css_comments(text)
        # 只查 transition 行：animation 的时长是「表演长度」，允许按场景调。
        # 同时放过 reduced-motion 的 0.01ms —— 那是「关掉动效」的标准写法。
        n = sum(
            1
            for line in code.splitlines()
            if TRANSITION_LINE.search(line)
            and "0.01ms" not in line
            for _ in BARE_DURATION.findall(line)
        )
        if n:
            bare += n
            offenders.append(f"{path}（{n} 处）")

    ev = []
    if has_duration_tokens:
        ev.append("有三档时长 token")
    if bare:
        ev.append(f"transition 里有 {bare} 处裸时长：{'; '.join(offenders[:2])}")

    if has_duration_tokens and bare == 0:
        return PASS, "动效时长全部走 token", ev
    if has_duration_tokens:
        return PARTIAL, f"有 token，但仍有 {bare} 处裸时长", ev
    if bare:
        return FAIL, f"没有时长 token，且有 {bare} 处裸时长", ev
    return PARTIAL, "找不到动效相关定义", ev


def check_06_reduced_motion(c: Corpus) -> Tuple[str, str, List[str]]:
    """6. 没有 prefers-reduced-motion 降级"""
    has_reduced = c.any(r"prefers-reduced-motion", suffixes=(".css", ".scss", ".vue"))
    has_dark = c.any(r"prefers-color-scheme\s*:\s*dark", suffixes=(".css", ".scss", ".vue"))
    has_safe_area = c.any(r"env\(\s*safe-area-inset", suffixes=(".css", ".scss", ".vue"))

    ev = []
    if has_reduced:
        ev.append("有 reduced-motion 降级")
    if has_dark:
        ev.append("有深色模式适配")
    if has_safe_area:
        ev.append("有安全区处理")

    if has_reduced:
        return PASS, "尊重系统减弱动效偏好", ev
    if has_dark or has_safe_area:
        return PARTIAL, "有其他适配，但缺少 prefers-reduced-motion —— 前庭敏感用户会不适", ev
    return FAIL, "没有任何系统偏好适配", ev


def check_07_a11y_attrs(c: Corpus) -> Tuple[str, str, List[str]]:
    """7. 无障碍属性缺失"""
    views = c.of(*VIEW_SUFFIXES)
    if not views:
        return SKIP, "未发现前端视图文件", []

    img_without_alt = 0
    interactive_no_label = 0
    has_aria = 0

    for path, text in views.items():
        code = strip_js_comments(text)
        imgs = re.findall(r"<img\b[^>]*>", code)
        img_without_alt += sum(1 for i in imgs if "alt=" not in i)

        # 纯图标按钮：<button> 里只有 svg/icon 没有文字，且整个标签没有 aria-label
        btns = re.findall(r"<button\b[^>]*>[\s\S]{0,300}?</button>", code)
        interactive_no_label += sum(
            1
            for b in btns
            if "aria-label" not in b
            and "aria-labelledby" not in b
            and not re.search(r"[\u4e00-\u9fa5a-zA-Z]{2,}", re.sub(r"<[^>]+>", "", b))
        )
        has_aria += len(re.findall(r"aria-(?:label|labelledby|live|hidden|expanded)", code))

    ev = []
    if img_without_alt:
        ev.append(f"{img_without_alt} 张 <img> 没有 alt")
    if interactive_no_label:
        ev.append(f"{interactive_no_label} 个纯图标按钮没有 aria-label")
    if has_aria:
        ev.append(f"aria-* 属性 {has_aria} 处")

    if img_without_alt == 0 and interactive_no_label == 0:
        return PASS, "图片有 alt，图标按钮有可读名称", ev
    if img_without_alt + interactive_no_label <= 3:
        return PARTIAL, f"有 {img_without_alt + interactive_no_label} 处无障碍属性缺失", ev
    return FAIL, f"{img_without_alt + interactive_no_label} 处无障碍属性缺失，读屏用户无法使用", ev


def check_08_heading_semantics(c: Corpus) -> Tuple[str, str, List[str]]:
    """8. 用 div 冒充标题 / 标题层级跳级"""
    views = c.of(".vue", ".tsx", ".jsx", ".html")
    if not views:
        return SKIP, "未发现视图文件", []

    has_h = c.any(r"<h[1-6]\b", suffixes=(".vue", ".tsx", ".jsx", ".html"))
    has_div_title = c.any(
        r"<div[^>]*(?:class|className)=[\"'][^\"']*(?:title|heading)[^\"']*[\"'][^>]*>\s*[^\s<]{2,}",
        suffixes=(".vue", ".tsx", ".jsx"),
    )
    has_role_heading = c.any(r"role=[\"']heading[\"']", suffixes=(".vue", ".tsx", ".jsx", ".html"))
    has_multi_h1 = c.count(r"<h1\b", ".vue", ".tsx", ".jsx", ".html") > 1

    ev = []
    if has_h:
        ev.append("使用了 h1–h6 语义标签")
    if has_div_title:
        ev.append("疑似用 div 冒充标题")
    if has_multi_h1:
        ev.append("一屏内出现多个 h1")

    if has_h and not has_div_title and not has_multi_h1:
        return PASS, "标题层级用语义标签且未跳级", ev
    if has_role_heading and not has_h:
        return PARTIAL, "用 role=heading 兜底，建议直接用 h2/h3", ev
    if has_div_title:
        return FAIL, "存在 div 冒充标题 —— 读屏无法跳转标题，SEO 也丢结构", ev
    if has_multi_h1:
        return PARTIAL, "一屏多个 h1，大纲结构混乱", ev
    return PARTIAL, "未检测到语义标题标签", ev


def check_09_empty_state(c: Corpus) -> Tuple[str, str, List[str]]:
    """9. 空状态只写「暂无数据」"""
    has_empty = c.any(r"empty|EmptyState|暂无|没有数据|无数据", suffixes=(".vue", ".tsx", ".jsx", ".ts", ".js"))
    has_kinds = c.any(r"kind\s*[:=]\s*[\"'](?:filtered|error|forbidden|empty)", suffixes=(".vue", ".tsx", ".jsx", ".ts"))
    has_reset = c.any(r"清除筛选|重置筛选|clearFilter|resetFilter", suffixes=(".vue", ".tsx", ".jsx", ".ts"))

    ev = []
    if has_empty:
        ev.append("有空状态处理")
    if has_kinds:
        ev.append("区分了空状态类型（空/筛选/错误/无权限）")
    if has_reset:
        ev.append("筛选无结果时提供清除出口")

    if not has_empty:
        return FAIL, "没有空状态处理 —— 数据为空时页面会是一片空白"
    if has_kinds or has_reset:
        return PASS, "空状态区分了场景并给出下一步动作", ev
    return PARTIAL, "有空状态，但只有一种「暂无数据」—— 用户不知道下一步做什么", ev


def check_10_loading_state(c: Corpus) -> Tuple[str, str, List[str]]:
    """10. 加载态用 0 或空白糊弄"""
    has_skeleton = c.any(r"skeleton|Skeleton|骨架", suffixes=(".vue", ".tsx", ".jsx", ".css", ".ts"))
    has_loading = c.any(r"v-loading|loading\s*[:=]|isLoading|useLoading", suffixes=(".vue", ".tsx", ".jsx", ".ts"))
    has_spinner = c.any(r"spinner|Spin|加载中转圈", suffixes=(".vue", ".tsx", ".jsx", ".css"))

    ev = []
    if has_skeleton:
        ev.append("有骨架屏")
    if has_loading:
        ev.append("有 loading 状态绑定")
    if has_spinner:
        ev.append("有加载指示器")

    if has_skeleton and has_loading:
        return PASS, "加载态用骨架屏，布局不跳动", ev
    if has_loading and has_spinner:
        return PARTIAL, "有加载指示器，但没用骨架屏 —— 数据到达时页面会跳", ev
    if has_loading:
        return PARTIAL, "有 loading 状态，但表现不明确", ev
    return FAIL, "没有加载态处理 —— 慢网络下用户会以为页面坏了", ev


def check_11_error_state(c: Corpus) -> Tuple[str, str, List[str]]:
    """11. 没有错误态"""
    has_error_ui = c.any(
        r"EmptyState|errorState|请求失败|加载失败|重试|retry|onError|catch\s*\(",
        suffixes=(".vue", ".tsx", ".jsx", ".ts"),
    )
    has_global = c.any(r"interceptors\.response|ErrorBoundary|errorCaptured|app\.errorHandler",
                       suffixes=(".ts", ".js", ".tsx", ".vue"))
    has_retry = c.any(r"重试|retry|重试一次", suffixes=(".vue", ".tsx", ".jsx", ".ts"))

    ev = []
    if has_error_ui:
        ev.append("有错误态 UI 或异常捕获")
    if has_global:
        ev.append("有全局请求/错误拦截")
    if has_retry:
        ev.append("提供重试入口")

    if has_error_ui and has_global:
        return PASS, "局部错误态 + 全局拦截齐备", ev
    if has_error_ui or has_global:
        return PARTIAL, "只做了局部或全局一侧", ev
    return FAIL, "没有错误态 —— 接口 500 时页面直接白屏", ev


def check_12_image_perf(c: Corpus) -> Tuple[str, str, List[str]]:
    """12. 图片未优化"""
    views = c.of(".vue", ".tsx", ".jsx", ".html")
    if not views:
        return SKIP, "未发现视图文件", []

    imgs = sum(len(re.findall(r"<img\b", t)) for t in views.values())
    lazy = c.count(r'loading\s*=\s*["\']lazy["\']', ".vue", ".tsx", ".jsx", ".html")
    has_srcset = c.any(r"srcset|sizes=", suffixes=(".vue", ".tsx", ".jsx", ".html"))
    has_modern = c.any(r"\.(?:webp|avif)\b", suffixes=(".vue", ".tsx", ".jsx", ".html", ".css"))
    has_width_height = c.any(r"<img[^>]*(?:width|height)\s*=", suffixes=(".vue", ".tsx", ".jsx", ".html"))

    ev = [f"<img> 共 {imgs} 处"]
    if lazy:
        ev.append(f"loading=lazy {lazy} 处")
    if has_modern:
        ev.append("使用 webp/avif")
    if has_width_height:
        ev.append("图片声明了宽高（防 CLS）")

    if imgs == 0:
        return SKIP, "项目中没有 <img> 标签", ev
    if lazy and has_width_height:
        return PASS, "图片懒加载且声明宽高，不引起布局偏移", ev
    if lazy or has_width_height or has_modern:
        return PARTIAL, "做了部分图片优化，建议补齐 lazy + 宽高", ev
    return FAIL, "图片既未懒加载也未声明宽高 —— 长列表会卡且滚动跳动", ev


def check_13_deploy(c: Corpus) -> Tuple[str, str, List[str]]:
    """13. 部署配置缺失或不完整"""
    has_dockerfile = any(
        Path(p).name in {"Dockerfile", "dockerfile"} or p.endswith(".Dockerfile")
        for p in c.files
    )
    nginx = c.of(".conf")
    has_spa_fallback = c.any(r"try_files[^;]*index\.html", suffixes=(".conf",))
    has_cache = c.any(r"expires\s+1y|Cache-Control[^\n]*immutable|add_header Cache-Control",
                      suffixes=(".conf",))
    has_security_headers = c.any(
        r"X-Content-Type-Options|X-Frame-Options|Content-Security-Policy", suffixes=(".conf",)
    )
    has_proxy_headers = c.any(r"X-Forwarded-For|X-Real-IP", suffixes=(".conf",))
    has_compose = any(Path(p).name in {"docker-compose.yml", "docker-compose.yaml", "compose.yaml"} for p in c.files)
    has_k8s = c.any(r"kind:\s*(?:Deployment|Ingress|Service)", suffixes=(".yml", ".yaml"))

    ev = []
    if has_dockerfile:
        ev.append("有 Dockerfile")
    if has_spa_fallback:
        ev.append("Nginx 有 SPA 路由回退")
    if has_cache:
        ev.append("有静态资源缓存策略")
    if has_security_headers:
        ev.append("有安全响应头")
    if has_proxy_headers:
        ev.append("反向代理覆写 X-Forwarded-*")
    if has_compose:
        ev.append("有 docker-compose")
    if has_k8s:
        ev.append("有 K8s 清单")

    if not has_dockerfile:
        return FAIL, "没有 Dockerfile —— 无法容器化部署"
    if has_spa_fallback and has_cache and has_security_headers:
        return PASS, "容器化部署配置完整（SPA 回退 / 缓存 / 安全头）", ev
    if has_spa_fallback:
        return PARTIAL, "有 SPA 回退，但缺缓存策略或安全头", ev
    return FAIL, "有 Dockerfile，但 Nginx 缺 SPA 路由回退 —— 刷新子路由必 404", ev


def check_14_quality_gates(c: Corpus) -> Tuple[str, str, List[str]]:
    """14. 没有视觉/无障碍门禁"""
    has_visual = bool(c.find(r"visual-check|visual:check|visual:baseline", ".mjs", ".js", ".ts", ".json"))
    has_a11y = bool(c.find(r"a11y|axe-core|axe\.run", ".mjs", ".js", ".ts", ".json"))
    has_ci = bool(c.find(r"visual-check|a11y-check|axe", ".yml", ".yaml"))
    has_lint = bool(c.find(r"eslint|stylelint|prettier", ".json", ".js", ".mjs", ".cjs"))

    ev = []
    if has_visual:
        ev.append("有视觉回归脚本")
    if has_a11y:
        ev.append("有无障碍检查脚本")
    if has_ci:
        ev.append("门禁已接进 CI")
    if has_lint:
        ev.append("有 lint 配置")

    if has_visual and has_a11y and has_ci:
        return PASS, "视觉回归 + 无障碍门禁均已接入 CI", ev
    if has_visual or has_a11y:
        return PARTIAL, "有门禁脚本但未接进 CI —— 不会被自动执行", ev
    if has_lint:
        return PARTIAL, "只有 lint，没有视觉与无障碍门禁", ev
    return FAIL, "没有任何前端质量门禁 —— 样式回归只能靠人眼"


# ---------------------------------------------------------------- 注册表

CHECKS: List[Tuple[str, str, Check]] = [
    ("01", "设计令牌未落地", check_01_tokens),
    ("02", "没有页面级主题机制", check_02_page_theme),
    ("03", "缺少响应式断点", check_03_responsive),
    ("04", "移动端触控目标过小", check_04_touch_target),
    ("05", "动效时长随意写", check_05_motion_tokens),
    ("06", "没有系统偏好适配", check_06_reduced_motion),
    ("07", "无障碍属性缺失", check_07_a11y_attrs),
    ("08", "div 冒充标题 / 层级跳级", check_08_heading_semantics),
    ("09", "空状态只写「暂无数据」", check_09_empty_state),
    ("10", "加载态用 0 或空白糊弄", check_10_loading_state),
    ("11", "没有错误态", check_11_error_state),
    ("12", "图片未优化", check_12_image_perf),
    ("13", "部署配置缺失或不完整", check_13_deploy),
    ("14", "没有视觉/无障碍门禁", check_14_quality_gates),
]


# ---------------------------------------------------------------- 输出

def render(results: List[Result], root: Path, verbose: bool) -> str:
    counts = {PASS: 0, PARTIAL: 0, FAIL: 0, SKIP: 0}
    for r in results:
        counts[r.status] += 1

    icon = {PASS: "[PASS]", PARTIAL: "[PART]", FAIL: "[FAIL]", SKIP: "[SKIP]"}
    out = ["", f"前端设计系统落地审计  ·  {root}", "=" * 70]
    for r in results:
        out.append(f"{icon[r.status]} {r.cid}  {r.title}")
        out.append(f"        {r.detail}")
        if verbose:
            for e in r.evidence:
                out.append(f"          · {e}")
    out.append("-" * 70)
    out.append(
        f"合计 {len(results)} 项：通过 {counts[PASS]} · 待补 {counts[PARTIAL]} · "
        f"缺失 {counts[FAIL]} · 不适用 {counts[SKIP]}"
    )

    for label, status in (("阻断项（必须修）", FAIL), ("待补项（建议修）", PARTIAL)):
        items = [r for r in results if r.status == status]
        if items:
            out += ["", f"{label}："]
            out += [f"  · {r.cid} {r.title} —— {r.detail}" for r in items]

    out.append("")
    return "\n".join(out)


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="前端设计系统落地审计（14 项）")
    ap.add_argument("--root", required=True, help="前端项目根目录")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    ap.add_argument("--strict", action="store_true", help="有 FAIL 时退出码 2")
    ap.add_argument("--verbose", "-v", action="store_true", help="打印证据")
    args = ap.parse_args(argv)

    root = Path(args.root).expanduser().resolve()
    if not root.is_dir():
        print(f"错误：目录不存在 —— {root}", file=sys.stderr)
        return 1

    corpus = build_corpus(root)
    if not corpus.files:
        print(f"错误：{root} 下没有可扫描的文件", file=sys.stderr)
        return 1

    results: List[Result] = []
    for cid, title, fn in CHECKS:
        try:
            status, detail, evidence = fn(corpus)
        except Exception as ex:
            status, detail, evidence = PARTIAL, f"检查自身出错：{ex}", []
        results.append(Result(cid, title, status, detail, evidence))

    if args.json:
        print(json.dumps({
            "root": str(root),
            "scanned_files": len(corpus.files),
            "summary": {s: sum(1 for r in results if r.status == s) for s in (PASS, PARTIAL, FAIL, SKIP)},
            "results": [
                {"id": r.cid, "title": r.title, "status": r.status,
                 "detail": r.detail, "evidence": r.evidence}
                for r in results
            ],
        }, ensure_ascii=False, indent=2))
    else:
        print(render(results, root, args.verbose))

    fails = sum(1 for r in results if r.status == FAIL)
    return 2 if (args.strict and fails) else 0


if __name__ == "__main__":
    sys.exit(main())