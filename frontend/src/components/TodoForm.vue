<script setup>
import { computed } from 'vue'

const props = defineProps({
  modelValue: { type: String, default: '' },
  busy: { type: Boolean, default: false },
})

const emit = defineEmits(['update:modelValue', 'submit'])

const remaining = computed(() => 200 - props.modelValue.length)
const nearLimit = computed(() => props.modelValue.length > 160)

function onInput(event) {
  emit('update:modelValue', event.target.value)
}
</script>

<template>
  <form class="todo-form" @submit.prevent="emit('submit')">
    <label class="sr-only" for="new-todo">添加新任务</label>
    <div class="todo-form__field">
      <svg class="todo-form__spark" viewBox="0 0 24 24" aria-hidden="true">
        <path
          d="M12 3v18M3 12h18"
          fill="none"
          stroke="currentColor"
          stroke-width="1.8"
          stroke-linecap="round"
        />
      </svg>
      <input
        id="new-todo"
        :value="modelValue"
        type="text"
        maxlength="200"
        autocomplete="off"
        placeholder="添加一件要做的事…"
        @input="onInput"
      />
      <span v-if="nearLimit" class="todo-form__counter">{{ remaining }}</span>
    </div>
    <button
      class="add-btn"
      type="submit"
      :disabled="busy || !modelValue.trim()"
      aria-label="添加任务"
    >
      <span v-if="busy" class="spinner" aria-hidden="true"></span>
      <svg v-else viewBox="0 0 24 24" aria-hidden="true">
        <path
          d="M12 5v14M5 12h14"
          fill="none"
          stroke="currentColor"
          stroke-width="2"
          stroke-linecap="round"
        />
      </svg>
      <span class="add-btn__label">添加</span>
    </button>
  </form>
</template>
