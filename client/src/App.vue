<template>
  <div class="app-shell" :class="{ 'sidebar-collapsed': collapsed, 'drawer-open': drawerOpen }">
    <!-- Overlay only renders on small screens (CSS hides it otherwise); click closes the drawer -->
    <div class="sidebar-overlay" @click="drawerOpen = false"></div>

    <aside id="app-sidebar" class="sidebar" :aria-label="t('nav.companyName')">
      <div class="sidebar-brand">
        <div class="logo-mark" aria-hidden="true">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M21 8l-9-5-9 5v8l9 5 9-5z M3 8l9 5 9-5 M12 13v8" />
          </svg>
        </div>
        <div class="logo sidebar-label">
          <h1>{{ t('nav.companyName') }}</h1>
          <span class="subtitle">{{ t('nav.subtitle') }}</span>
        </div>
      </div>

      <nav class="sidebar-nav">
        <router-link
          v-for="item in navItems"
          :key="item.to"
          :to="item.to"
          :class="{ active: $route.path === item.to }"
          :title="t(item.labelKey)"
          :aria-label="t(item.labelKey)"
        >
          <svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <path :d="item.icon" />
          </svg>
          <span class="sidebar-label">{{ t(item.labelKey) }}</span>
        </router-link>
      </nav>

      <button
        type="button"
        class="collapse-toggle"
        :title="collapsed ? 'Expand sidebar' : 'Collapse sidebar'"
        :aria-label="collapsed ? 'Expand sidebar' : 'Collapse sidebar'"
        :aria-expanded="!collapsed"
        @click="toggleCollapsed"
      >
        <svg class="nav-icon collapse-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <path d="M15 6l-6 6 6 6" />
        </svg>
        <span class="sidebar-label">{{ collapsed ? 'Expand' : 'Collapse' }}</span>
      </button>
    </aside>

    <div class="content-column">
      <header class="topbar">
        <button
          type="button"
          class="hamburger"
          aria-label="Open navigation"
          aria-controls="app-sidebar"
          :aria-expanded="drawerOpen"
          @click="drawerOpen = !drawerOpen"
        >
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true">
            <path d="M4 6h16 M4 12h16 M4 18h16" />
          </svg>
        </button>
        <FilterBar class="topbar-filters" />
        <div class="topbar-actions">
          <LanguageSwitcher />
          <ProfileMenu
            @show-profile-details="showProfileDetails = true"
            @show-tasks="showTasks = true"
          />
        </div>
      </header>

      <main class="main-content">
        <router-view />
      </main>
    </div>

    <ProfileDetailsModal
      :is-open="showProfileDetails"
      @close="showProfileDetails = false"
    />

    <TasksModal
      :is-open="showTasks"
      :tasks="tasks"
      @close="showTasks = false"
      @add-task="addTask"
      @delete-task="deleteTask"
      @toggle-task="toggleTask"
    />
  </div>
</template>

<script>
import { ref, onMounted, onBeforeUnmount, computed, watch } from 'vue'
import { useRoute } from 'vue-router'
import { api } from './api'
import { useAuth } from './composables/useAuth'
import { useI18n } from './composables/useI18n'
import FilterBar from './components/FilterBar.vue'
import ProfileMenu from './components/ProfileMenu.vue'
import ProfileDetailsModal from './components/ProfileDetailsModal.vue'
import TasksModal from './components/TasksModal.vue'
import LanguageSwitcher from './components/LanguageSwitcher.vue'

export default {
  name: 'App',
  components: {
    FilterBar,
    ProfileMenu,
    ProfileDetailsModal,
    TasksModal,
    LanguageSwitcher
  },
  setup() {
    const { currentUser } = useAuth()
    const { t } = useI18n()
    const showProfileDetails = ref(false)
    const showTasks = ref(false)
    const apiTasks = ref([])
    const route = useRoute()

    // Nav config drives the sidebar; `icon` is an SVG path (24x24 viewBox, stroke-only)
    const navItems = [
      { to: '/', labelKey: 'nav.overview', icon: 'M3 3h7v7H3z M14 3h7v7h-7z M14 14h7v7h-7z M3 14h7v7H3z' },
      { to: '/inventory', labelKey: 'nav.inventory', icon: 'M21 8l-9-5-9 5v8l9 5 9-5z M3 8l9 5 9-5 M12 13v8' },
      { to: '/orders', labelKey: 'nav.orders', icon: 'M9 4h6v3H9z M7 5H5v16h14V5h-2 M9 12h6 M9 16h6' },
      { to: '/spending', labelKey: 'nav.finance', icon: 'M3 20h18 M6 16v-5 M12 16V6 M18 16v-8' },
      { to: '/demand', labelKey: 'nav.demandForecast', icon: 'M3 17l6-6 4 4 8-8 M15 7h6v6' },
      { to: '/reports', labelKey: 'nav.reports', icon: 'M14 3H6v18h12V7z M14 3v4h4 M9 13h6 M9 17h6' }
    ]

    // Collapsed (icon rail) state is persisted. localStorage access is wrapped in
    // try/catch because it throws in private mode / when storage is blocked; in that
    // case we fall back to the default (expanded) and simply don't persist.
    const COLLAPSE_KEY = 'sidebarCollapsed'
    const readCollapsed = () => {
      try {
        return window.localStorage.getItem(COLLAPSE_KEY) === 'true'
      } catch (err) {
        return false
      }
    }
    // `userCollapsed` is ONLY the user's saved preference. It is written solely by the
    // toggle button, never by viewport changes.
    const userCollapsed = ref(readCollapsed())
    const toggleCollapsed = () => {
      userCollapsed.value = !userCollapsed.value
      try {
        window.localStorage.setItem(COLLAPSE_KEY, String(userCollapsed.value))
      } catch (err) {
        // Storage unavailable: state still works for this session
      }
    }

    // Compact viewport flag (<= 1024px). On tablet / small laptop widths we force the
    // icon rail. This is deliberately a separate flag combined in a computed, instead of
    // setting userCollapsed on resize: writing to the preference would permanently turn a
    // user's "expanded" choice into "collapsed" just because the window was briefly narrow
    // (e.g. rotating a tablet), and it would be restored wrongly on the next wide load.
    // The phone drawer (< 768px) is unaffected: the rail CSS is gated by min-width: 768px.
    const COMPACT_QUERY = '(max-width: 1024px)'
    const compactMql = typeof window !== 'undefined' && window.matchMedia
      ? window.matchMedia(COMPACT_QUERY)
      : null
    const isCompact = ref(compactMql ? compactMql.matches : false)
    const onCompactChange = (e) => {
      isCompact.value = e.matches
    }
    // Rail is shown if the user chose it OR the viewport is too narrow for the full sidebar.
    const collapsed = computed(() => userCollapsed.value || isCompact.value)

    // Remove the listener on unmount: the MediaQueryList outlives the component, so an
    // un-removed listener would keep the destroyed instance alive and keep mutating its state
    // (leak, and duplicate listeners under HMR).
    onMounted(() => {
      if (compactMql) {
        isCompact.value = compactMql.matches
        compactMql.addEventListener('change', onCompactChange)
      }
    })
    onBeforeUnmount(() => {
      if (compactMql) compactMql.removeEventListener('change', onCompactChange)
    })

    // Off-canvas drawer (< 768px). Close on navigation, otherwise the drawer would
    // stay open and cover the page the user just navigated to.
    const drawerOpen = ref(false)
    watch(() => route.path, () => {
      drawerOpen.value = false
    })
    const onKeydown = (e) => {
      if (e.key === 'Escape') drawerOpen.value = false
    }
    onMounted(() => window.addEventListener('keydown', onKeydown))
    onBeforeUnmount(() => window.removeEventListener('keydown', onKeydown))

    // Merge mock tasks from currentUser with API tasks
    const tasks = computed(() => {
      return [...currentUser.value.tasks, ...apiTasks.value]
    })

    const loadTasks = async () => {
      try {
        apiTasks.value = await api.getTasks()
      } catch (err) {
        console.error('Failed to load tasks:', err)
      }
    }

    const addTask = async (taskData) => {
      try {
        const newTask = await api.createTask(taskData)
        // Add new task to the beginning of the array
        apiTasks.value.unshift(newTask)
      } catch (err) {
        console.error('Failed to add task:', err)
      }
    }

    const deleteTask = async (taskId) => {
      try {
        // Check if it's a mock task (from currentUser)
        const isMockTask = currentUser.value.tasks.some(t => t.id === taskId)

        if (isMockTask) {
          // Remove from mock tasks
          const index = currentUser.value.tasks.findIndex(t => t.id === taskId)
          if (index !== -1) {
            currentUser.value.tasks.splice(index, 1)
          }
        } else {
          // Remove from API tasks
          await api.deleteTask(taskId)
          apiTasks.value = apiTasks.value.filter(t => t.id !== taskId)
        }
      } catch (err) {
        console.error('Failed to delete task:', err)
      }
    }

    const toggleTask = async (taskId) => {
      try {
        // Check if it's a mock task (from currentUser)
        const mockTask = currentUser.value.tasks.find(t => t.id === taskId)

        if (mockTask) {
          // Toggle mock task status
          mockTask.status = mockTask.status === 'pending' ? 'completed' : 'pending'
        } else {
          // Toggle API task
          const updatedTask = await api.toggleTask(taskId)
          const index = apiTasks.value.findIndex(t => t.id === taskId)
          if (index !== -1) {
            apiTasks.value[index] = updatedTask
          }
        }
      } catch (err) {
        console.error('Failed to toggle task:', err)
      }
    }

    onMounted(loadTasks)

    return {
      t,
      navItems,
      collapsed,
      toggleCollapsed,
      drawerOpen,
      showProfileDetails,
      showTasks,
      tasks,
      addTask,
      deleteTask,
      toggleTask
    }
  }
}
</script>

<style>
:root {
  /* Slate scale */
  --color-text: #0f172a;
  --color-text-muted: #64748b;
  --color-border: #e2e8f0;
  --color-surface: #ffffff;
  --color-bg: #f8fafc;
  --color-hover: #f1f5f9;

  /* One accent */
  --color-accent: #2563eb;
  --color-accent-soft: #eff6ff;

  /* Status */
  --color-success: #059669;
  --color-info: #2563eb;
  --color-warning: #ca8a04;
  --color-danger: #dc2626;

  /* Spacing scale (4px base) */
  --space-1: 0.25rem;
  --space-2: 0.5rem;
  --space-3: 0.75rem;
  --space-4: 1rem;
  --space-6: 1.5rem;
  --space-8: 2rem;

  --radius-sm: 6px;
  --radius-md: 10px;
  --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.06);

  --sidebar-width: 240px;
  --sidebar-width-collapsed: 64px;
  --topbar-height: 64px;
}

* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
  background: var(--color-bg);
  color: #1e293b;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

/* Shell: sidebar | content column. minmax(0, 1fr) lets wide tables shrink instead of
   stretching the page (no horizontal page scroll). */
.app-shell {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr);
  min-height: 100vh;
}

.content-column {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

/* Sidebar */
.sidebar {
  position: sticky;
  top: 0;
  height: 100vh;
  width: var(--sidebar-width);
  background: var(--color-surface);
  border-right: 1px solid var(--color-border);
  display: flex;
  flex-direction: column;
  padding: var(--space-4) var(--space-3);
  gap: var(--space-4);
  overflow-x: hidden;
  overflow-y: auto;
  transition: width 0.2s ease;
  z-index: 200;
}

.sidebar-brand {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: 0 var(--space-2);
  min-height: 40px;
}

.logo-mark {
  flex-shrink: 0;
  width: 32px;
  height: 32px;
  border-radius: var(--radius-sm);
  background: var(--color-accent);
  color: #ffffff;
  display: flex;
  align-items: center;
  justify-content: center;
}

.logo-mark svg {
  width: 20px;
  height: 20px;
}

.logo {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.logo h1 {
  font-size: 1rem;
  font-weight: 700;
  color: var(--color-text);
  letter-spacing: -0.025em;
  white-space: nowrap;
}

.subtitle {
  font-size: 0.75rem;
  color: var(--color-text-muted);
  font-weight: 400;
  line-height: 1.3;
}

.sidebar-nav {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  flex: 1;
}

.sidebar-nav a,
.collapse-toggle {
  position: relative;
  display: flex;
  align-items: center;
  gap: var(--space-3);
  height: 40px;
  padding: 0 var(--space-3);
  color: var(--color-text-muted);
  text-decoration: none;
  font-family: inherit;
  font-weight: 500;
  font-size: 0.938rem;
  border: none;
  background: none;
  border-radius: var(--radius-sm);
  cursor: pointer;
  white-space: nowrap;
  transition: background-color 0.15s ease, color 0.15s ease;
}

.sidebar-nav a:hover,
.collapse-toggle:hover {
  color: var(--color-text);
  background: var(--color-hover);
}

.sidebar-nav a.active {
  color: var(--color-accent);
  background: var(--color-accent-soft);
}

/* 3px left indicator for the active item */
.sidebar-nav a.active::before {
  content: '';
  position: absolute;
  left: 0;
  top: 8px;
  bottom: 8px;
  width: 3px;
  border-radius: 0 3px 3px 0;
  background: var(--color-accent);
}

.sidebar-nav a:focus-visible,
.collapse-toggle:focus-visible,
.hamburger:focus-visible {
  outline: 2px solid var(--color-accent);
  outline-offset: 2px;
}

.nav-icon {
  width: 20px;
  height: 20px;
  flex-shrink: 0;
}

.collapse-icon {
  transition: transform 0.2s ease;
}

.collapse-toggle {
  border-top: 1px solid var(--color-border);
  border-radius: 0;
  margin-top: auto;
  height: 48px;
}

.sidebar-overlay,
.hamburger {
  display: none;
}

/* Icon rail: desktop only. On mobile the drawer is always full width with labels. */
@media (min-width: 768px) {
  .sidebar-collapsed .sidebar {
    width: var(--sidebar-width-collapsed);
  }

  .sidebar-collapsed .sidebar-label {
    display: none;
  }

  .sidebar-collapsed .sidebar-brand {
    justify-content: center;
    padding: 0;
  }

  .sidebar-collapsed .sidebar-nav a,
  .sidebar-collapsed .collapse-toggle {
    justify-content: center;
    padding: 0;
  }

  .sidebar-collapsed .collapse-icon {
    transform: rotate(180deg);
  }

  /* Tooltip-friendly focus: links already carry title/aria-label; in the rail a
     inset ring stays visible inside the 64px width (an outset outline would be clipped
     by the sidebar's overflow-x: hidden). */
  .sidebar-collapsed .sidebar-nav a:focus-visible,
  .sidebar-collapsed .collapse-toggle:focus-visible {
    outline-offset: -2px;
    background: var(--color-hover);
  }
}

/* Tablet / small laptop: rail is forced by JS (isCompact). The manual toggle is hidden
   here because it would only change the saved preference with no visible effect. */
@media (min-width: 768px) and (max-width: 1024px) {
  .collapse-toggle {
    display: none;
  }
}

/* Topbar: lives inside the content column; hosts filters, language and profile.
   No overflow set here on purpose, so the absolutely positioned dropdowns are not clipped. */
.topbar {
  position: sticky;
  top: 0;
  z-index: 100;
  min-height: var(--topbar-height);
  display: flex;
  align-items: center;
  gap: var(--space-4);
  padding: var(--space-2) var(--space-8);
  background: var(--color-surface);
  border-bottom: 1px solid var(--color-border);
  box-shadow: var(--shadow-sm);
}

.topbar-filters {
  flex: 1;
  min-width: 0;
}

.topbar-actions {
  display: flex;
  align-items: center;
  gap: var(--space-4);
  flex-shrink: 0;
  margin-left: auto;
}

.hamburger {
  align-items: center;
  justify-content: center;
  width: 40px;
  height: 40px;
  flex-shrink: 0;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-sm);
  background: var(--color-surface);
  color: var(--color-text);
  cursor: pointer;
}

.hamburger svg {
  width: 20px;
  height: 20px;
}

@media (max-width: 767px) {
  .app-shell {
    grid-template-columns: minmax(0, 1fr);
  }

  /* Off-canvas drawer: fixed and translated out of view until .drawer-open */
  .sidebar {
    position: fixed;
    left: 0;
    top: 0;
    bottom: 0;
    width: var(--sidebar-width);
    max-width: 85vw;
    transform: translateX(-100%);
    transition: transform 0.2s ease;
    z-index: 300;
  }

  .drawer-open .sidebar {
    transform: translateX(0);
  }

  /* Collapse toggle is meaningless for the drawer */
  .collapse-toggle {
    display: none;
  }

  .sidebar-overlay {
    display: block;
    position: fixed;
    inset: 0;
    background: rgba(15, 23, 42, 0.4);
    z-index: 250;
    opacity: 0;
    pointer-events: none;
    transition: opacity 0.2s ease;
  }

  .drawer-open .sidebar-overlay {
    opacity: 1;
    pointer-events: auto;
  }

  .hamburger {
    display: inline-flex;
  }

  .topbar {
    flex-wrap: wrap;
    padding: var(--space-2) var(--space-4);
  }

  .topbar-actions {
    order: 2;
    margin-left: auto;
  }

  .topbar-filters {
    order: 3;
    flex-basis: 100%;
  }

  .main-content {
    padding: var(--space-4);
    /* Some views have fixed-width charts/grids that are wider than a phone.
       Scroll inside the content area instead of letting the whole page scroll sideways. */
    overflow-x: auto;
  }
}

.main-content {
  flex: 1;
  max-width: 1400px;
  width: 100%;
  margin: 0 auto;
  padding: var(--space-6) var(--space-8);
}

.page-header {
  margin-bottom: var(--space-6);
}

.page-header h2 {
  font-size: 1.875rem;
  font-weight: 700;
  color: var(--color-text);
  margin-bottom: 0.375rem;
  letter-spacing: -0.025em;
}

.page-header p {
  color: var(--color-text-muted);
  font-size: 0.938rem;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: var(--space-4);
  margin-bottom: var(--space-6);
}

.stat-card {
  background: var(--color-surface);
  padding: var(--space-6);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-sm);
  border: 1px solid var(--color-border);
  transition: all 0.2s ease;
}

.stat-card:hover {
  border-color: #cbd5e1;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.06);
}

.stat-label {
  color: var(--color-text-muted);
  font-size: 0.875rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  margin-bottom: 0.625rem;
}

.stat-value {
  font-size: 2.25rem;
  font-weight: 700;
  color: var(--color-text);
  letter-spacing: -0.025em;
}

.stat-card.warning .stat-value {
  color: var(--color-warning);
}

.stat-card.success .stat-value {
  color: var(--color-success);
}

.stat-card.danger .stat-value {
  color: var(--color-danger);
}

.stat-card.info .stat-value {
  color: var(--color-accent);
}

.card {
  background: var(--color-surface);
  border-radius: var(--radius-md);
  padding: var(--space-6);
  border: 1px solid var(--color-border);
  box-shadow: var(--shadow-sm);
  margin-bottom: var(--space-6);
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1rem;
  padding-bottom: 0.875rem;
  border-bottom: 1px solid var(--color-border);
}

.card-title {
  font-size: 1.125rem;
  font-weight: 700;
  color: var(--color-text);
  letter-spacing: -0.025em;
}

.table-container {
  overflow-x: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
}

thead {
  background: var(--color-bg);
  border-top: 1px solid var(--color-border);
  border-bottom: 1px solid var(--color-border);
}

th {
  text-align: left;
  padding: var(--space-3) var(--space-4);
  /* Only takes effect inside a vertically scrolling table wrapper (e.g. max-height) */
  position: sticky;
  top: 0;
  background: var(--color-bg);
  font-weight: 600;
  color: #475569;
  font-size: 0.75rem;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

td {
  padding: var(--space-3) var(--space-4);
  border-top: 1px solid #f1f5f9;
  color: #334155;
  font-size: 0.875rem;
}

tbody tr {
  transition: background-color 0.15s ease;
}

tbody tr:hover {
  background: var(--color-hover);
}

.badge {
  display: inline-block;
  padding: var(--space-1) var(--space-3);
  border-radius: 999px;
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.025em;
}

.badge.success {
  background: #d1fae5;
  color: #065f46;
}

.badge.warning {
  background: #fed7aa;
  color: #92400e;
}

.badge.danger {
  background: #fecaca;
  color: #991b1b;
}

.badge.info {
  background: #dbeafe;
  color: #1e40af;
}

.badge.increasing {
  background: #d1fae5;
  color: #065f46;
}

.badge.decreasing {
  background: #fecaca;
  color: #991b1b;
}

.badge.stable {
  background: #e0e7ff;
  color: #3730a3;
}

.badge.high {
  background: #fecaca;
  color: #991b1b;
}

.badge.medium {
  background: #fed7aa;
  color: #92400e;
}

.badge.low {
  background: #dbeafe;
  color: #1e40af;
}

.loading {
  text-align: center;
  padding: var(--space-8);
  color: var(--color-text-muted);
  font-size: 0.938rem;
}

.error {
  background: #fef2f2;
  border: 1px solid #fecaca;
  color: #991b1b;
  padding: 1rem;
  border-radius: 8px;
  margin: 1rem 0;
  font-size: 0.938rem;
}
</style>
