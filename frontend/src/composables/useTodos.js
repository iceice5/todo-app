import { computed, reactive, ref } from 'vue'
import {
  clearCompleted as clearCompletedRequest,
  createTodo,
  deleteTodo,
  getStats,
  listTodos,
  updateTodo,
} from '../api/todos'

export const PAGE_SIZE = 5

export function useTodos() {
  const todos = ref([])
  const loading = ref(true)
  const refreshing = ref(false)
  const loadFailed = ref(false)
  const adding = ref(false)
  const clearing = ref(false)
  const filter = ref('all')
  const query = ref('')
  const error = ref('')
  const pagination = reactive({ page: 1, pageSize: PAGE_SIZE, total: 0, pages: 0 })
  const stats = ref({ total: 0, active: 0, completed: 0 })
  const pendingIds = reactive(new Set())

  let errorTimer = null
  let requestToken = 0

  function dismissError() {
    error.value = ''
    if (errorTimer) {
      clearTimeout(errorTimer)
      errorTimer = null
    }
  }

  function notify(message) {
    error.value = message instanceof Error ? message.message : String(message)
    if (errorTimer) clearTimeout(errorTimer)
    errorTimer = setTimeout(dismissError, 4200)
  }

  function replaceTodo(updated) {
    const index = todos.value.findIndex((item) => item.id === updated.id)
    if (index !== -1) todos.value.splice(index, 1, updated)
  }

  const completionRate = computed(() =>
    stats.value.total === 0
      ? 0
      : Math.round((stats.value.completed / stats.value.total) * 100),
  )

  /**
   * Fetch one page plus the global counters.
   *
   * `silent` refreshes keep the current rows on screen (no skeleton), which is
   * what mutations and search use. `resetPage` jumps back to the first page.
   */
  async function load({ page = null, resetPage = false, silent = false } = {}) {
    if (resetPage) pagination.page = 1
    else if (page !== null) pagination.page = Math.max(1, page)

    const token = ++requestToken
    if (silent) {
      refreshing.value = true
    } else {
      loading.value = true
      loadFailed.value = false
    }

    try {
      const [data, nextStats] = await Promise.all([
        listTodos({
          status: filter.value,
          q: query.value.trim(),
          page: pagination.page,
          pageSize: pagination.pageSize,
        }),
        getStats(),
      ])
      if (token !== requestToken) return

      // Deleting the last item of the last page can leave us out of range.
      if (data.total > 0 && data.pages > 0 && pagination.page > data.pages) {
        pagination.page = data.pages
        return await load({ silent: true })
      }

      todos.value = data.items
      pagination.page = data.page
      pagination.total = data.total
      pagination.pages = data.pages
      stats.value = nextStats
      loadFailed.value = false
    } catch (err) {
      if (token !== requestToken) return
      if (todos.value.length === 0) loadFailed.value = true
      notify(err)
    } finally {
      if (token === requestToken) {
        loading.value = false
        refreshing.value = false
      }
    }
  }

  function goToPage(page) {
    if (page < 1 || page > pagination.pages || page === pagination.page) return
    load({ page, silent: true })
  }

  async function addTodo(title) {
    const value = title.trim()
    if (!value || adding.value) return false
    adding.value = true
    try {
      await createTodo(value)
      filter.value = 'all'
      query.value = ''
      await load({ resetPage: true, silent: true })
      return true
    } catch (err) {
      notify(err)
      return false
    } finally {
      adding.value = false
    }
  }

  async function toggleTodo(todo) {
    if (pendingIds.has(todo.id)) return
    const nextCompleted = !todo.completed
    pendingIds.add(todo.id)
    todo.completed = nextCompleted
    try {
      replaceTodo(await updateTodo(todo.id, { completed: nextCompleted }))
      await load({ silent: true })
    } catch (err) {
      todo.completed = !nextCompleted
      notify(err)
    } finally {
      pendingIds.delete(todo.id)
    }
  }

  async function renameTodo(todo, title) {
    const value = title.trim()
    if (!value) return false
    if (value === todo.title) return true
    if (pendingIds.has(todo.id)) return false

    const previousTitle = todo.title
    pendingIds.add(todo.id)
    todo.title = value
    try {
      replaceTodo(await updateTodo(todo.id, { title: value }))
      await load({ silent: true })
      return true
    } catch (err) {
      todo.title = previousTitle
      notify(err)
      return false
    } finally {
      pendingIds.delete(todo.id)
    }
  }

  async function removeTodo(todo) {
    if (pendingIds.has(todo.id)) return
    const index = todos.value.findIndex((item) => item.id === todo.id)
    if (index === -1) return

    pendingIds.add(todo.id)
    todos.value = todos.value.filter((item) => item.id !== todo.id)
    try {
      await deleteTodo(todo.id)
      await load({ silent: true })
    } catch (err) {
      todos.value.splice(Math.min(index, todos.value.length), 0, todo)
      notify(err)
    } finally {
      pendingIds.delete(todo.id)
    }
  }

  async function clearCompleted() {
    if (clearing.value || stats.value.completed === 0) return

    clearing.value = true
    todos.value = todos.value.filter((todo) => !todo.completed)
    try {
      await clearCompletedRequest()
      await load({ silent: true })
    } catch (err) {
      await load({ silent: true })
      notify(err)
    } finally {
      clearing.value = false
    }
  }

  function isPending(id) {
    return pendingIds.has(id)
  }

  return {
    todos,
    pagination,
    stats,
    completionRate,
    filter,
    query,
    loading,
    refreshing,
    loadFailed,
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
  }
}
