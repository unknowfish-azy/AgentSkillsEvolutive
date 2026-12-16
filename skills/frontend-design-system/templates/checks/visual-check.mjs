#!/usr/bin/env node
/**
 * 视觉回归门禁
 * ----------------------------------------------------------------------------
 * 把页面在四档视口下截图，与基线比对。任何一档有差异就退出码 1。
 *
 * 用法：
 *   node visual-check.mjs --base-url http://127.0.0.1:4173 --update   # 生成基线
 *   node visual-check.mjs --base-url http://127.0.0.1:4173            # 比对
 *
 * 依赖：playwright-core（或 playwright）。浏览器优先用本机 Chrome/Edge，
 * 也可用 CHROME_PATH 指定可执行文件；CI 上跑 `npx playwright install chromium`。
 *
 * 为什么按「视口」而不是「设备」分档：
 * 1440 是设计稿、1280 是最常见笔记本、768 是平板竖屏（断点边界）、
 * 390 是 iPhone 逻辑宽度。四档能覆盖 95% 的布局断裂。
 */

import { spawn } from 'node:child_process'
import { createHash } from 'node:crypto'
import { existsSync } from 'node:fs'
import { mkdir, readFile, writeFile, readdir } from 'node:fs/promises'
import { dirname, resolve, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '../..')
const BASELINE_DIR = resolve(ROOT, 'tests/visual/baseline')
const CURRENT_DIR = resolve(ROOT, 'tests/visual/current')

// ---------------- 参数 ----------------
const args = process.argv.slice(2)
function arg(name, fallback) {
  const i = args.indexOf(`--${name}`)
  return i >= 0 && args[i + 1] ? args[i + 1] : fallback
}
const BASE_URL = arg('base-url', 'http://127.0.0.1:4173')
const UPDATE = args.includes('--update')
const ONLY = arg('only', '')
const WAIT = Number(arg('wait', '1200'))
const FULL_PAGE = !args.includes('--viewport-only')

const VIEWPORTS = [
  { name: '1440', width: 1440, height: 900 },
  { name: '1280', width: 1280, height: 800 },
  { name: '768', width: 768, height: 1024 },
  { name: '390', width: 390, height: 844 },
]

const ROUTES = [
  { name: 'home', path: '/' },
  { name: 'list', path: '/list' },
  { name: 'detail', path: '/detail' },
  { name: 'form', path: '/form' },
  { name: 'empty', path: '/empty' },
]

// ---------------- 浏览器 ----------------
async function loadPlaywright() {
  try {
    return await import('playwright-core')
  } catch {
    try {
      return await import('playwright')
    } catch {
      console.error('缺少 playwright-core / playwright，先执行：npm i -D playwright-core')
      process.exit(1)
    }
  }
}

/** 依次尝试：环境变量 → 本机 Edge → 本机 Chrome → Playwright 自带 chromium */
async function launchBrowser(pw) {
  const candidates = []
  if (process.env.CHROME_PATH) candidates.push({ executablePath: process.env.CHROME_PATH })

  const platform = process.platform
  if (platform === 'win32') {
    candidates.push(
      { channel: 'msedge' },
      { channel: 'chrome' },
      { executablePath: 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe' },
      { executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe' },
    )
  } else if (platform === 'darwin') {
    candidates.push(
      { executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' },
      { channel: 'chrome' },
    )
  } else {
    candidates.push({ channel: 'chromium' })
  }
  candidates.push({})   // 兜底：Playwright 自带

  let lastError
  for (const opts of candidates) {
    try {
      return await pw.chromium.launch({
        headless: true,
        args: ['--no-sandbox', '--disable-dev-shm-usage', '--font-render-hinting=none'],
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
function sha(buf) {
  return createHash('sha256').update(buf).digest('hex')
}

async function main() {
  const pw = await loadPlaywright()
  const browser = await launchBrowser(pw)

  const routes = ONLY ? ROUTES.filter((r) => r.name === ONLY) : ROUTES
  const results = []

  await mkdir(CURRENT_DIR, { recursive: true })
  if (UPDATE) await mkdir(BASELINE_DIR, { recursive: true })

  const context = await browser.newContext({
    deviceScaleFactor: 1,
    reducedMotion: 'reduce',   // 关掉动效，否则每次截图都不一样
  })

  for (const vp of VIEWPORTS) {
    const page = await context.newPage()
    await page.setViewportSize({ width: vp.width, height: vp.height })

    for (const route of routes) {
      const url = `${BASE_URL}${route.path}`
      try {
        await page.goto(url, { waitUntil: 'networkidle', timeout: 20_000 })
      } catch (err) {
        results.push({
          viewport: vp.name,
          route: route.name,
          status: 'ERROR',
          detail: `页面打开失败：${err.message.split('\n')[0]}`,
        })
        continue
      }

      // 等字体与图片稳定，否则抗锯齿差异会造成假阳性
      await page.evaluate(() => document.fonts?.ready)
      await page.waitForTimeout(WAIT)

      const file = `${route.name}-${vp.name}.png`
      const currentPath = join(CURRENT_DIR, file)
      const baselinePath = join(BASELINE_DIR, file)

      const buf = await page.screenshot({ path: currentPath, fullPage: FULL_PAGE })

      if (UPDATE) {
        await writeFile(baselinePath, buf)
        results.push({ viewport: vp.name, route: route.name, status: 'BASELINE' })
        continue
      }

      if (!existsSync(baselinePath)) {
        results.push({
          viewport: vp.name,
          route: route.name,
          status: 'MISSING',
          detail: '没有基线，先跑 --update',
        })
        continue
      }

      const baseline = await readFile(baselinePath)
      const same = sha(baseline) === sha(buf)

      results.push({
        viewport: vp.name,
        route: route.name,
        status: same ? 'PASS' : 'DIFF',
        detail: same ? '' : `差异：${baselinePath}`,
      })
    }
    await page.close()
  }

  await context.close()
  await browser.close()

  // ---------------- 报告 ----------------
  const icon = { PASS: '✓', DIFF: '✗', MISSING: '?', ERROR: '!', BASELINE: '○' }
  console.log('\n视觉回归')
  console.log('='.repeat(64))
  for (const r of results) {
    console.log(`${icon[r.status]} ${r.viewport.padEnd(5)} ${r.route.padEnd(10)} ${r.status}${r.detail ? '  ' + r.detail : ''}`)
  }
  console.log('-'.repeat(64))

  const failed = results.filter((r) => ['DIFF', 'MISSING', 'ERROR'].includes(r.status))
  console.log(
    `合计 ${results.length} 张：通过 ${results.filter((r) => r.status === 'PASS').length} · ` +
      `失败 ${failed.length}`,
  )
  console.log(`当前截图目录：${CURRENT_DIR}`)
  console.log()

  if (UPDATE) {
    console.log(`已写入 ${results.length} 张基线：${BASELINE_DIR}`)
    return 0
  }
  if (failed.length) {
    console.log('处理方式：')
    console.log('  1. 打开 tests/visual/current 与 tests/visual/baseline 逐张对比')
    console.log('  2. 确认是预期变更 → 重新生成基线：node visual-check.mjs --base-url ... --update')
    console.log('  3. 非预期 → 修 CSS，不要直接覆盖基线')
    return 1
  }
  return 0
}

main().then(process.exit).catch((err) => {
  console.error(err)
  process.exit(1)
})