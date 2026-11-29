<script setup>
import { computed } from 'vue'
import TodoItem from './TodoItem.vue'

const props = defineProps({
  todos: { type: Array, required: true },
  total: { type: Number, default: 0 },
  loading: { type: Boolean, default: false },
  refreshing: { type: Boolean, default: false },
  loadFailed: { type: Boolean, default: false },
  query: { type: String, default: '' },
  filter: { type: String, default: 'all' },
  isPending: { type: Function, required: true },
})

const emit = defineEmits([
  'toggle',
  'rename',
  'remove',
  'retry',
  'filter',
  'clear-search',
])

const emptyState = computed(() => {
  if (props.total === 0) {
    return {
      title: '清单还是空的',
      copy: '写下一件小事，让今天有个开始。',
      action: null,
    }
  }
  if (props.query.trim()) {
    return {
      title: '没有找到匹配的任务',
      copy: `没有与「${props.query.trim()}」相关的任务，换个关键词试试。`,
      action: { label: '清除搜索', event: 'clear-search' },
    }
  }
  if (props.filter === 'active') {
    return {
      title: '进行中的任务都清空了',
      copy: '做得不错，所有事情都已完成。',
      action: { label: '查看全部', event: 'filter' },
    }
  }
  if (props.filter === 'completed') {
    return {
      title: '还没有完成的任务',
      copy: '完成第一件小事后，它会出现在这里。',
      action: { label: '查看进行中', event: 'filter' },
    }
  }
  return {
    title: '这里暂时没有任务',
    copy: '添加一件新任务，继续今天的节奏。',
    action: null,
  }
})

function runAction() {
  if (!emptyState.value.action) return
  if (emptyState.value.action.event === 'clear-search') {
    emit('clear-search')
  } else {
    emit('filter', 'all')
  }
}
</script>

<template>
  <div class="todo-list" :class="{ 'is-refreshing': refreshing }">
    <div v-if="loading" class="skeleton-list" aria-label="正在加载任务" aria-busy="true">
      <div v-for="n in 5" :key="n" class="skeleton-row">
        <span class="skeleton skeleton--check"></span>
        <span class="skeleton skeleton--text" :style="{ width: `${58 + n * 9}%` }"></span>
      </div>
    </div>

    <div v-else-if="loadFailed" class="state state--error">
      <div class="state__icon">
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <path
            d="M12 8v5M12 16.5v.1"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
            stroke-linecap="round"
          />
          <circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="1.6" />
        </svg>
      </div>
      <h3>任务加载失败</h3>
      <p>请确认后端服务正在运行，然后重试。</p>
      <button class="ghost-btn" type="button" @click="emit('retry')">重新加载</button>
    </div>

    <TransitionGroup v-else-if="todos.length" name="task" tag="ul" class="task-list">
      <TodoItem
        v-for="todo in todos"
        :key="todo.id"
        :todo="todo"
        :pending="isPending(todo.id)"
        @toggle="emit('toggle', $event)"
        @rename="(item, title) => emit('rename', item, title)"
        @remove="emit('remove', $event)"
      />
    </TransitionGroup>

    <div v-else class="state">
      <div class="state__icon" aria-hidden="true">
        <svg v-if="total === 0" viewBox="0 0 48 48">
          <rect
            x="9"
            y="7"
            width="30"
            height="34"
            rx="7"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
          />
          <path
            d="M16 17h16M16 24h16M16 31h9"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
            stroke-linecap="round"
          />
        </svg>
        <svg v-else viewBox="0 0 48 48">
          <circle cx="21" cy="21" r="13" fill="none" stroke="currentColor" stroke-width="2" />
          <path
            d="m31 31 9 9"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
            stroke-linecap="round"
          />
        </svg>
      </div>
      <h3>{{ emptyState.title }}</h3>
      <p>{{ emptyState.copy }}</p>
      <button
        v-if="emptyState.action"
        class="ghost-btn"
        type="button"
        @click="runAction"
      >
        {{ emptyState.action.label }}
      </button>
    </div>
  </div>
</template>
