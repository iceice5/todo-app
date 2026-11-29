<script setup>
import { computed, nextTick, ref } from 'vue'

const props = defineProps({
  todo: { type: Object, required: true },
  pending: { type: Boolean, default: false },
})

const emit = defineEmits(['toggle', 'rename', 'remove'])

const editing = ref(false)
const draft = ref('')
const input = ref(null)

const timeLabel = computed(() => {
  const date = new Date(props.todo.created_at)
  if (Number.isNaN(date.getTime())) return ''

  const now = new Date()
  const yesterday = new Date(now)
  yesterday.setDate(now.getDate() - 1)

  const time = `${String(date.getHours()).padStart(2, '0')}:${String(date.getMinutes()).padStart(2, '0')}`
  if (date.toDateString() === now.toDateString()) return `今天 ${time}`
  if (date.toDateString() === yesterday.toDateString()) return `昨天 ${time}`
  return `${date.getMonth() + 1}月${date.getDate()}日`
})

async function startEdit() {
  if (props.pending || editing.value) return
  draft.value = props.todo.title
  editing.value = true
  await nextTick()
  input.value?.focus()
  input.value?.select()
}

function save() {
  if (!editing.value) return
  const value = draft.value.trim()
  editing.value = false
  if (!value || value === props.todo.title) {
    draft.value = props.todo.title
    return
  }
  emit('rename', props.todo, value)
}

function cancel() {
  if (!editing.value) return
  editing.value = false
  draft.value = props.todo.title
}

function onKeydown(event) {
  if (event.key === 'Enter') {
    event.preventDefault()
    save()
  } else if (event.key === 'Escape') {
    event.preventDefault()
    cancel()
  }
}
</script>

<template>
  <li class="todo" :class="{ 'is-done': todo.completed, 'is-pending': pending }">
    <button
      class="todo-check"
      :class="{ 'is-checked': todo.completed }"
      type="button"
      role="checkbox"
      :aria-checked="todo.completed"
      :aria-label="todo.completed ? `将「${todo.title}」标记为未完成` : `将「${todo.title}」标记为完成`"
      :disabled="pending"
      @click="emit('toggle', todo)"
    >
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path
          d="m5 12.5 4.5 4.5L19 7.5"
          fill="none"
          stroke="currentColor"
          stroke-width="2.4"
          stroke-linecap="round"
          stroke-linejoin="round"
        />
      </svg>
    </button>

    <div class="todo-body">
      <input
        v-if="editing"
        ref="input"
        v-model="draft"
        class="todo-edit"
        type="text"
        maxlength="200"
        aria-label="编辑任务标题"
        @keydown="onKeydown"
        @blur="save"
      />
      <p v-else class="todo-title" :title="todo.title" @dblclick="startEdit">
        {{ todo.title }}
      </p>
      <span class="todo-time">{{ timeLabel }}</span>
    </div>

    <div class="todo-actions">
      <button
        class="icon-btn"
        type="button"
        title="编辑"
        aria-label="编辑任务"
        :disabled="pending"
        @click="startEdit"
      >
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <path
            d="M4 20h4.2L19 9.2a2.1 2.1 0 0 0 0-3L17.8 5a2.1 2.1 0 0 0-3 0L4 15.8V20Z"
            fill="none"
            stroke="currentColor"
            stroke-width="1.7"
            stroke-linejoin="round"
          />
          <path d="m13.6 6.2 4.2 4.2" fill="none" stroke="currentColor" stroke-width="1.7" />
        </svg>
      </button>
      <button
        class="icon-btn icon-btn--danger"
        type="button"
        title="删除"
        aria-label="删除任务"
        :disabled="pending"
        @click="emit('remove', todo)"
      >
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <path
            d="M4 7h16M9.5 7V5.4c0-.8.6-1.4 1.4-1.4h2.2c.8 0 1.4.6 1.4 1.4V7M7 7l.8 12.1c.1 1 .9 1.9 2 1.9h4.4c1.1 0 1.9-.8 2-1.9L17 7M10.2 11v6M13.8 11v6"
            fill="none"
            stroke="currentColor"
            stroke-width="1.7"
            stroke-linecap="round"
            stroke-linejoin="round"
          />
        </svg>
      </button>
    </div>
  </li>
</template>
