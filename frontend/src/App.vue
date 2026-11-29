<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import TodoForm from './components/TodoForm.vue'
import TodoFooter from './components/TodoFooter.vue'
import TodoList from './components/TodoList.vue'
import TodoPager from './components/TodoPager.vue'
import { useTodos } from './composables/useTodos'

const {
  todos,
  pagination,
  stats,
  completionRate,
  filter,
  query,
  loading,
  loadFailed,
  refreshing,
  adding,
  clearing,
  error,
  load,
  goToPage,
  addTodo,
  toggleTodo,
  renameTodo,
  removeTodo,
  clearCompleted,
  isPending,
  dismissError,
} = useTodos()

const newTitle = ref('')

const filters = [
  { key: 'all', label: '全部' },
  { key: 'active', label: '进行中' },
  { key: 'completed', label: '已完成' },
]

const todayLabel = computed(() => {
  const now = new Date()
  const weekdays = ['星期日', '星期一', '星期二', '星期三', '星期四', '星期五', '星期六']
  return `${now.getMonth() + 1}月${now.getDate()}日 · ${weekdays[now.getDay()]}`
})

const headline = computed(() => {
  if (stats.value.total === 0) return '从一个想法开始'
  if (stats.value.active === 0) return '全部完成，漂亮。'
  return `还有 ${stats.value.active} 件事`
})

const eyebrow = computed(() => {
  if (stats.value.total === 0) return '把今天安排得刚刚好'
  if (stats.value.active === 0) return '享受完成后的轻松'
  return '保持专注，一件一件来'
})

function countFor(key) {
  if (key === 'active') return stats.value.active
  if (key === 'completed') return stats.value.completed
  return stats.value.total
}

let searchTimer = null

async function handleAdd() {
  const added = await addTodo(newTitle.value)
  if (added) newTitle.value = ''
}

function handleFilter(key) {
  if (filter.value === key) return
  filter.value = key
  if (searchTimer) {
    clearTimeout(searchTimer)
    searchTimer = null
  }
  load({ resetPage: true })
}

function handleSearch(value) {
  query.value = value
  if (searchTimer) clearTimeout(searchTimer)
  searchTimer = setTimeout(() => {
    searchTimer = null
    load({ resetPage: true, silent: true })
  }, 250)
}

function clearSearch() {
  if (searchTimer) {
    clearTimeout(searchTimer)
    searchTimer = null
  }
  if (query.value === '') return
  query.value = ''
  load({ resetPage: true, silent: true })
}

onMounted(() => load())
onBeforeUnmount(() => {
  if (searchTimer) clearTimeout(searchTimer)
})
</script>

<template>
  <div class="page">
    <div class="ambient ambient--one" aria-hidden="true"></div>
    <div class="ambient ambient--two" aria-hidden="true"></div>

    <main class="shell">
      <header class="topbar">
        <div class="brand">
          <span class="brand__mark" aria-hidden="true">
            <svg viewBox="0 0 24 24">
              <path
                d="m5 12.5 4.4 4.4L19 7"
                fill="none"
                stroke="currentColor"
                stroke-width="2.4"
                stroke-linecap="round"
                stroke-linejoin="round"
              />
            </svg>
          </span>
          <span class="brand__name">Focus</span>
        </div>
        <p class="today">{{ todayLabel }}</p>
      </header>

      <section class="hero">
        <p class="hero__eyebrow"><span></span>{{ eyebrow }}</p>
        <h1>今天，要<span>完成</span>什么？</h1>
        <p class="hero__copy">把想做的事写下来，一件一件，慢慢完成。</p>
      </section>

      <section class="panel" aria-label="待办清单">
        <TodoForm
          v-model="newTitle"
          :busy="adding"
          @submit="handleAdd"
        />

        <div v-if="stats.total > 0" class="summary">
          <div
            class="ring"
            :style="{ '--progress': `${completionRate}%` }"
            role="img"
            :aria-label="`已完成 ${completionRate}%`"
          >
            <div class="ring__inner">
              <strong>{{ completionRate }}<small>%</small></strong>
            </div>
          </div>
          <div class="summary__copy">
            <strong>{{ headline }}</strong>
            <span>已完成 {{ stats.completed }} 项 · 共 {{ stats.total }} 项</span>
          </div>
        </div>

        <div v-if="stats.total > 0" class="toolbar">
          <div class="filters" role="tablist" aria-label="筛选任务">
            <button
              v-for="item in filters"
              :key="item.key"
              class="filter"
              :class="{ 'is-active': filter === item.key }"
              type="button"
              role="tab"
              :aria-selected="filter === item.key"
              @click="handleFilter(item.key)"
            >
              {{ item.label }}
              <span class="filter__count">{{ countFor(item.key) }}</span>
            </button>
          </div>

          <div class="search" :class="{ 'has-value': query }">
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <circle cx="11" cy="11" r="7" fill="none" stroke="currentColor" stroke-width="1.8" />
              <path
                d="m16.2 16.2 4 4"
                fill="none"
                stroke="currentColor"
                stroke-width="1.8"
                stroke-linecap="round"
              />
            </svg>
            <input
              :value="query"
              type="search"
              placeholder="搜索任务"
              aria-label="搜索任务"
              @input="handleSearch($event.target.value)"
            />
            <button
              v-if="query"
              class="search__clear"
              type="button"
              aria-label="清除搜索"
              @click="clearSearch"
            >
              <svg viewBox="0 0 24 24" aria-hidden="true">
                <path
                  d="m7 7 10 10M17 7 7 17"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="1.8"
                  stroke-linecap="round"
                />
              </svg>
            </button>
          </div>
        </div>

        <TodoList
          :todos="todos"
          :total="stats.total"
          :refreshing="refreshing"
          :loading="loading"
          :load-failed="loadFailed"
          :query="query"
          :filter="filter"
          :is-pending="isPending"
          @toggle="toggleTodo"
          @rename="renameTodo"
          @remove="removeTodo"
          @retry="load()"
          @filter="handleFilter"
          @clear-search="clearSearch"
        />

        <TodoPager
          v-if="pagination.pages > 1"
          :page="pagination.page"
          :pages="pagination.pages"
          :total="pagination.total"
          :page-size="pagination.pageSize"
          :disabled="refreshing"
          @change="goToPage"
        />

        <TodoFooter
          v-if="stats.total > 0 && !loading && !loadFailed"
          :stats="stats"
          :clearing="clearing"
          @clear="clearCompleted"
        />
      </section>

      <footer class="page-footer">
        <p>Focus · 数据保存在本地 SQLite</p>
        <a href="/api/docs" target="_blank" rel="noreferrer">API 文档</a>
      </footer>
    </main>

    <Transition name="toast">
      <div v-if="error" class="toast" role="alert" aria-live="assertive">
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="1.8" />
          <path
            d="M12 7.5v5.2M12 16.4v.1"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
            stroke-linecap="round"
          />
        </svg>
        <span>{{ error }}</span>
        <button type="button" aria-label="关闭提示" @click="dismissError">
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path
              d="m7 7 10 10M17 7 7 17"
              fill="none"
              stroke="currentColor"
              stroke-width="1.8"
              stroke-linecap="round"
            />
          </svg>
        </button>
      </div>
    </Transition>
  </div>
</template>
