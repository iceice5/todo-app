<script setup>
defineProps({
  stats: { type: Object, required: true },
  clearing: { type: Boolean, default: false },
})

defineEmits(['clear'])
</script>

<template>
  <footer class="list-footer">
    <p class="list-footer__count">
      <strong>{{ stats.active }}</strong> 项待完成
      <span aria-hidden="true">·</span>
      共 {{ stats.total }} 项
    </p>
    <button
      class="clear-btn"
      type="button"
      :disabled="stats.completed === 0 || clearing"
      @click="$emit('clear')"
    >
      <span v-if="clearing" class="spinner spinner--dark" aria-hidden="true"></span>
      <svg v-else viewBox="0 0 24 24" aria-hidden="true">
        <path
          d="M4 7h16M9.5 7V5.4c0-.8.6-1.4 1.4-1.4h2.2c.8 0 1.4.6 1.4 1.4V7M7 7l.8 12.1c.1 1 .9 1.9 2 1.9h4.4c1.1 0 1.9-.8 2-1.9L17 7"
          fill="none"
          stroke="currentColor"
          stroke-width="1.7"
          stroke-linecap="round"
          stroke-linejoin="round"
        />
      </svg>
      清除已完成<span v-if="stats.completed">（{{ stats.completed }}）</span>
    </button>
  </footer>
</template>
