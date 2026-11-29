import { computed, reactive, ref } from 'vue'
import {
  clearCompleted as clearCompletedRequest,
  createTodo,
  deleteTodo,
  listTodos,
  updateTodo,
} from '../api/todos'

export function useTodos() {
  const todos = ref([])
  const loading = ref(true)
  const loadFailed = ref(false)
  const adding = ref(false)
  const clearing = ref(false)
  const filter = ref('all')
  const query = ref('')
  const error = ref('')
  const pendingIds = reactive(new Set())

  let errorTimer = null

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

  const orderedTodos = computed(() =>
    [...todos.value].sort((a, b) => {
      if (a.completed !== b.completed) return a.completed ? 1 : -1
      const byDate = new Date(b.created_at) - new Date(a.created_at)
      return byDate !== 0 ? byDate : b.id - a.id
    }),
  )

  const stats = computed(() => {
    const total = todos.value.length
    const completed = todos.value.filter((todo) => todo.completed).length
    return { total, active: total - completed, completed }
  })

  const visibleTodos = computed(() => {
    const keyword = query.value.trim().toLowerCase()
    return orderedTodos.value.filter((todo) => {
      if (filter.value === 'active' && todo.completed) return false
      if (filter.value === 'completed' && !todo.completed) return false
      return !keyword || todo.title.toLowerCase().includes(keyword)
    })
  })

  const completionRate = computed(() =>
    stats.value.total === 0
      ? 0
      : Math.round((stats.value.completed / stats.value.total) * 100),
  )

  async function load() {
    loading.value = true
    loadFailed.value = false
    try {
      todos.value = await listTodos()
    } catch (err) {
      loadFailed.value = true
      notify(err)
    } finally {
      loading.value = false
    }
  }

  async function addTodo(title) {
    const value = title.trim()
    if (!value || adding.value) return false
    adding.value = true
    try {
      const created = await createTodo(value)
      todos.value.unshift(created)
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
    } catch (err) {
      todos.value.splice(Math.min(index, todos.value.length), 0, todo)
      notify(err)
    } finally {
      pendingIds.delete(todo.id)
    }
  }

  async function clearCompleted() {
    if (clearing.value) return
    const removed = todos.value.filter((todo) => todo.completed)
    if (removed.length === 0) return

    clearing.value = true
    todos.value = todos.value.filter((todo) => !todo.completed)
    try {
      await clearCompletedRequest()
    } catch (err) {
      todos.value = [...todos.value, ...removed]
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
    orderedTodos,
    visibleTodos,
    stats,
    completionRate,
    filter,
    query,
    loading,
    loadFailed,
    adding,
    clearing,
    error,
    load,
    addTodo,
    toggleTodo,
    renameTodo,
    removeTodo,
    clearCompleted,
    isPending,
    dismissError,
  }
}
