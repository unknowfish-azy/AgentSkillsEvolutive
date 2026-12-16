<!--
  布局壳：侧栏 + 顶栏 + 内容区 + 方向感知的路由过渡。

  用法：
    <AppShell :menus="menus" :identity="identity">
      <RouterView v-slot="{ Component, route }">
        <component :is="Component" :key="route.path" />
      </RouterView>
    </AppShell>

  三个容易忽略的点：
    1. 路由过渡方向由「菜单序号」决定，不是 by 路径字符串比较 —— 后者在
       多级菜单里会乱。
    2. 移动端侧栏变抽屉，且必须锁 body 滚动。
    3. 移动端布局挂 .glass-mobile，桌面端不挂 —— 玻璃在桌面上显廉价。
-->
<template>
  <div
    class="app-shell"
    :class="{ 'glass-mobile': isMobile }"
    :style="{ '--app-sidebar-width': sidebarWidth }"
  >
    <!-- 侧栏 -->
    <aside v-if="!isMobile" class="app-sidebar">
      <div class="app-brand">
        <span class="app-brand__mark">{{ brandMark }}</span>
        <span class="app-brand__name">{{ brandName }}</span>
      </div>

      <nav class="app-nav">
        <template v-for="group in menus" :key="group.title">
          <p v-if="group.title" class="app-nav__group">{{ group.title }}</p>
          <RouterLink
            v-for="(item, idx) in group.items"
            :key="item.path"
            :to="item.path"
            class="app-nav__item"
            :class="{ 'is-active': isActive(item.path) }"
            @click="markOrder(idx)"
          >
            <span v-if="item.icon" class="app-nav__icon">{{ item.icon }}</span>
            <span>{{ item.label }}</span>
            <span v-if="item.badge" class="app-nav__badge">{{ item.badge }}</span>
          </RouterLink>
        </template>
      </nav>

      <div class="app-sidebar__foot">
        <slot name="sidebar-foot" />
      </div>
    </aside>

    <!-- 移动端顶栏 -->
    <header v-if="isMobile" class="app-bar">
      <button class="app-bar__burger" aria-label="打开菜单" @click="drawerOpen = true">
        <span /><span /><span />
      </button>
      <span class="app-bar__title">{{ currentTitle }}</span>
      <slot name="app-bar-right" />
    </header>

    <!-- 移动端抽屉 -->
    <Teleport to="body">
      <Transition name="overlay-fade">
        <div v-if="drawerOpen" class="app-drawer__mask" @click="drawerOpen = false" />
      </Transition>
      <Transition name="drawer-slide">
        <aside v-if="drawerOpen" class="app-drawer">
          <div class="app-drawer__head">
            <span class="app-brand__name">{{ brandName }}</span>
            <button class="app-drawer__close" aria-label="关闭菜单" @click="drawerOpen = false">
              ✕
            </button>
          </div>
          <nav class="app-nav">
            <template v-for="group in menus" :key="group.title">
              <p v-if="group.title" class="app-nav__group">{{ group.title }}</p>
              <RouterLink
                v-for="item in group.items"
                :key="item.path"
                :to="item.path"
                class="app-nav__item"
                :class="{ 'is-active': isActive(item.path) }"
                @click="drawerOpen = false"
              >
                <span v-if="item.icon" class="app-nav__icon">{{ item.icon }}</span>
                <span>{{ item.label }}</span>
              </RouterLink>
            </template>
          </nav>
        </aside>
      </Transition>
    </Teleport>

    <!-- 内容区 -->
    <div class="app-main">
      <slot name="topbar" />

      <main class="app-content">
        <slot />
      </main>

      <footer v-if="$slots.footer" class="app-footer">
        <slot name="footer" />
      </footer>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'

export interface NavItem {
  path: string
  label: string
  icon?: string
  badge?: string | number
}

export interface NavGroup {
  title?: string
  items: NavItem[]
}

const props = withDefaults(
  defineProps<{
    menus: NavGroup[]
    brandName?: string
    brandMark?: string
    sidebarWidth?: string
  }>(),
  {
    brandName: '应用',
    brandMark: '◆',
    sidebarWidth: '232px',
  },
)

const route = useRoute()
const isMobile = ref(false)
const drawerOpen = ref(false)
/** 当前菜单序号，决定路由过渡方向 */
const order = ref(0)

const flatPaths = computed(() => props.menus.flatMap((g) => g.items.map((i) => i.path)))

const currentTitle = computed(() => {
  for (const g of props.menus) {
    const hit = g.items.find((i) => i.path === route.path)
    if (hit) return hit.label
  }
  return props.brandName ?? ''
})

function isActive(path: string) {
  return route.path === path || route.path.startsWith(path + '/')
}

/** 记录「点了第几个菜单」，用于判断前进/后退 */
function markOrder(idx: number) {
  order.value = idx
}

/** 路由过渡名：序号变大=前进，变小=后退 */
const routeTransition = computed(() => (order.value >= 0 ? 'route-forward' : 'route-back'))

function syncViewport() {
  isMobile.value = window.matchMedia('(max-width: 768px)').matches
}

/** 抽屉打开时锁 body 滚动，关闭时还原 —— 否则抽屉下面还能滚 */
watch(drawerOpen, (open) => {
  document.body.style.overflow = open ? 'hidden' : ''
})

onMounted(() => {
  syncViewport()
  window.addEventListener('resize', syncViewport)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', syncViewport)
  document.body.style.overflow = ''
})

defineExpose({ routeTransition, flatPaths })
</script>

<style scoped>
.app-shell {
  display: flex;
  min-height: 100%;
  position: relative;
  z-index: 1;
}

/* ---------- 侧栏 ---------- */
.app-sidebar {
  position: sticky;
  top: 0;
  display: flex;
  flex-direction: column;
  flex-shrink: 0;
  width: var(--app-sidebar-width);
  height: 100vh;
  padding: var(--app-space-5) var(--app-space-3);
  border-right: 1px solid var(--app-border);
  background: var(--app-surface);
}

.app-brand {
  display: flex;
  align-items: center;
  gap: var(--app-space-2);
  padding: 0 var(--app-space-2) var(--app-space-5);
}

.app-brand__mark {
  display: grid;
  place-items: center;
  width: 30px;
  height: 30px;
  border-radius: var(--app-radius-sm);
  background: linear-gradient(135deg, var(--page-accent), var(--page-accent-light));
  color: #fff;
  font-size: 13px;
}

.app-brand__name {
  font-size: var(--app-text-md);
  font-weight: var(--app-weight-bold);
  letter-spacing: -0.02em;
  color: var(--app-text);
}

.app-nav {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 2px;
  overflow-y: auto;
}

.app-nav__group {
  margin: var(--app-space-4) 0 var(--app-space-2);
  padding: 0 var(--app-space-2);
  font-size: 11px;
  font-weight: var(--app-weight-semibold);
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--app-text-muted);
}

.app-nav__item {
  display: flex;
  align-items: center;
  gap: var(--app-space-2);
  padding: 9px var(--app-space-2);
  border-radius: var(--app-radius-sm);
  color: var(--app-text-sub);
  font-size: var(--app-text-sm);
  font-weight: var(--app-weight-medium);
  text-decoration: none;
  transition:
    background var(--app-transition),
    color var(--app-transition);
}

.app-nav__item:hover {
  background: var(--app-surface-2);
  color: var(--app-text);
}

.app-nav__item.is-active {
  background: var(--page-accent-soft);
  color: var(--page-accent);
}

.app-nav__icon {
  width: 18px;
  text-align: center;
  opacity: 0.8;
}

.app-nav__badge {
  margin-left: auto;
  padding: 1px 7px;
  border-radius: var(--app-radius-pill);
  background: var(--app-danger);
  color: #fff;
  font-size: 10px;
  font-variant-numeric: tabular-nums;
}

.app-sidebar__foot {
  padding-top: var(--app-space-3);
  border-top: 1px solid var(--app-border);
}

/* ---------- 移动端顶栏 ---------- */
.app-bar {
  position: sticky;
  top: 0;
  z-index: var(--app-z-sticky);
  display: flex;
  align-items: center;
  gap: var(--app-space-3);
  height: var(--app-header-height);
  padding: 0 var(--app-space-4);
  border-bottom: 1px solid var(--app-border);
  background: var(--app-surface);
}

.app-bar__burger {
  display: grid;
  gap: 4px;
  width: 40px;
  height: 40px;
  place-content: center;
  border: 0;
  background: none;
}

.app-bar__burger span {
  display: block;
  width: 18px;
  height: 1.5px;
  border-radius: 2px;
  background: var(--app-text);
}

.app-bar__title {
  flex: 1;
  font-size: var(--app-text-md);
  font-weight: var(--app-weight-semibold);
  color: var(--app-text);
}

/* ---------- 抽屉 ---------- */
.app-drawer__mask {
  position: fixed;
  inset: 0;
  z-index: var(--app-z-drawer);
  background: rgba(8, 37, 33, 0.32);
  -webkit-backdrop-filter: blur(2px);
  backdrop-filter: blur(2px);
}

.app-drawer {
  position: fixed;
  top: 0;
  bottom: 0;
  left: 0;
  z-index: calc(var(--app-z-drawer) + 1);
  display: flex;
  flex-direction: column;
  width: min(280px, 82vw);
  padding: var(--app-space-4) var(--app-space-3);
  background: var(--app-surface);
  box-shadow: var(--app-shadow-lg);
}

.app-drawer__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 var(--app-space-2) var(--app-space-3);
}

.app-drawer__close {
  width: 36px;
  height: 36px;
  border: 0;
  border-radius: var(--app-radius-sm);
  background: var(--app-surface-2);
  color: var(--app-text-sub);
  font-size: 14px;
}

/* ---------- 内容区 ---------- */
.app-main {
  display: flex;
  flex: 1;
  flex-direction: column;
  min-width: 0;
}

.app-content {
  flex: 1;
}

.app-footer {
  padding: var(--app-space-5) var(--app-gutter);
  border-top: 1px solid var(--app-border);
  font-size: var(--app-text-xs);
  color: var(--app-text-muted);
  text-align: center;
}

@media (max-width: 768px) {
  .app-shell {
    flex-direction: column;
  }
}
</style>