#!/usr/bin/env node
/**
 * 无障碍门禁（axe-core，WCAG 2.1 A/AA）
 * ----------------------------------------------------------------------------
 * 门禁标准：serious / critical 违规必须为 0；minor / moderate 写入报告不阻断。
 *
 * 用法：
 *   node a11y-check.mjs --base-url http://127.0.0.1:4173
 *   node a11y-check.mjs --base-url http://127.0.0.1:4173 --report ./a11y.json
 *
 * 依赖：playwright-core + axe-core
 *   npm i -D playwright-core axe-core
 *
 * 为什么必须做：
 * 「对比度不足」和「图片没有 alt」这两类问题，靠肉眼 review 一定能漏，
 * 而它们恰好是 WCAG AA 的硬性要求，也是无障碍诉讼里最常见的诉由。
 */

import { spawn } from 'node:child_process'
import { existsSync } from 'node:fs'
import { mkdir, readFile, writeFile } from 'node:fs/promises'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '../..')
const REPORT_PATH = resolve(ROOT, 'tests/a11y-report.json')

const args = process.argv.slice(2)
function arg(name, fallback) {
  const i = args.indexOf(`--${name}`)
  return i >= 0 && args[i + 1] ? args[i + 1] : fallback
}
const BASE_URL = arg('base-url', 'http://127.0.0.1:4173')
const REPORT = arg('report', REPORT_PATH)
const ONLY = arg('only', '')
const FAIL_ON = arg('fail-on', 'serious')   // serious | critical

const PAGES = [
  { name: 'home', path: '/' },
  { name: 'list', path: '/list' },
  { name: 'detail', path: '/detail' },
  { name: 'form', path: '/form' },
  { name: 'empty', path: '/empty' },
]

/** 按严重度排序，报告更好读 */
const SEVERITY_ORDER = { critical: 0, serious: 1, moderate: 2, minor: 3 }

// ---------------- 浏览器 ----------------
async function loadModule(name, hint) {
  try {
    return await import(name)
  } catch {
    console.error(`缺少 ${name}：${hint}`)
    process.exit(1)
  }
}

async function launchBrowser(pw) {
  const candidates = []
  if (process.env.CHROME_PATH) candidates.push({ executablePath: process.env.CHROME_PATH })
  if (process.platform === 'win32') {
    candidates.push(
      { channel: 'msedge' },
      { channel: 'chrome' },
      { executablePath: 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe' },
    )
  } else if (process.platform === 'darwin') {
    candidates.push({ executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' })
  }
  candidates.push({})

  let lastError
  for (const opts of candidates) {
    try {
      return await pw.chromium.launch({
        headless: true,
        args: ['--no-sandbox', '--disable-dev-shm-usage'],
        ...opts,
      })
    } catch (err) {
      lastError = err
    }
  }
  console.error('无法启动浏览器：', lastError?.message)
  process.exit(1)
}

// ---------------- 主流程 ----------------
async function main() {
  const pw = await loadModule('playwright-core', 'npm i -D playwright-core')
  const axeModule = await loadModule('axe-core', 'npm i -D axe-core')
  const axeSource = axeModule.default?.source ?? axeModule.source

  const browser = await launchBrowser(pw)
  const context = await browser.newContext({ reducedMotion: 'reduce' })

  const pages = ONLY ? PAGES.filter((p) => p.name === ONLY) : PAGES
  const report = { generatedAt: new Date().toISOString(), baseUrl: BASE_URL, pages: [] }
  let blocked = 0

  for (const p of pages) {
    const page = await context.newPage()
    const entry = { name: p.name, path: p.path, violations: [], incomplete: [], passes: 0 }

    try {
      await page.goto(`${BASE_URL}${p.path}`, { waitUntil: 'networkidle', timeout: 20_000 })
      await page.evaluate(() => document.fonts?.ready)
      await page.waitForTimeout(600)

      await page.addScriptTag({ content: axeSource })
      const result = await page.evaluate(async () => {
        // @ts-ignore
        return window.axe.run(document, {
          runOnly: {
            type: 'tag',
            values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'],
          },
        })
      })

      entry.violations = result.violations
        .map((v) => ({
          id: v.id,
          impact: v.impact,
          help: v.help,
          helpUrl: v.helpUrl,
          nodes: v.nodes.length,
          targets: v.nodes.slice(0, 5).map((n) => n.target.join(' ')),
          failureSummary: v.nodes[0]?.failureSummary?.split('\n').slice(0, 4).join(' | '),
        }))
        .sort((a, b) => SEVERITY_ORDER[a.impact] - SEVERITY_ORDER[b.impact])

      entry.incomplete = result.incomplete.map((v) => ({
        id: v.id,
        impact: v.impact,
        nodes: v.nodes.length,
      }))
      entry.passes = result.passes.length

      const blocking = entry.violations.filter((v) => v.impact === 'critical' || v.impact === 'serious')
      if (blocking.length) blocked += blocking.length
    } catch (err) {
      entry.error = err.message.split('\n')[0]
      blocked += 1
    }

    report.pages.push(entry)
    await page.close()
  }

  await context.close()
  await browser.close()

  await mkdir(dirname(REPORT), { recursive: true })
  await writeFile(REPORT, JSON.stringify(report, null, 2), 'utf8')

  // ---------------- 报告 ----------------
  console.log('\n无障碍检查（axe-core · WCAG 2.1 A/AA）')
  console.log('='.repeat(68))
  for (const p of report.pages) {
    if (p.error) {
      console.log(`! ${p.name.padEnd(10)} 页面检查失败：${p.error}`)
      continue
    }
    const v = p.violations.length
    const icon = v === 0 ? '✓' : p.violations.some((x) => x.impact === 'critical' || x.impact === 'serious') ? '✗' : '△'
    console.log(`${icon} ${p.name.padEnd(10)} 违规 ${v} 项 · 通过规则 ${p.passes} 条`)
    for (const item of p.violations) {
      const tag = item.impact === 'critical' ? '[严重]' : item.impact === 'serious' ? '[高]' : '[低]'
      console.log(`    ${tag} ${item.id} — ${item.help}（${item.nodes} 处）`)
      for (const t of item.targets.slice(0, 3)) {
        console.log(`           ${t}`)
      }
      if (item.failureSummary) console.log(`           ${item.failureSummary}`)
    }
  }
  console.log('-'.repeat(68))
  console.log(`阻断项（serious/critical）：${blocked}`)
  console.log(`报告：${REPORT}`)
  console.log()

  if (blocked) {
    console.log('常见修法：')
    console.log('  · color-contrast    → 文字色改用 --app-text-sub / --app-text，不要用 --app-text-muted')
    console.log('  · image-alt         → 装饰图 alt=""，信息图写清内容')
    console.log('  · label            → 每个 input 都要有 <label for> 或 aria-label')
    console.log('  · button-name      → 图标按钮加 aria-label')
    console.log('  · heading-order    → 标题层级不能跳级（h2 直接到 h4 会报）')
    return 1
  }
  return 0
}

main().then(process.exit).catch((err) => {
  console.error(err)
  process.exit(1)
})