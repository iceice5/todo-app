<script setup>
import { computed } from 'vue'

const props = defineProps({
  page: { type: Number, required: true },
  pages: { type: Number, required: true },
  total: { type: Number, required: true },
  pageSize: { type: Number, required: true },
  disabled: { type: Boolean, default: false },
})

const emit = defineEmits(['change'])

const rangeStart = computed(() => (props.total === 0 ? 0 : (props.page - 1) * props.pageSize + 1))
const rangeEnd = computed(() => Math.min(props.page * props.pageSize, props.total))

/** Compact page list: 1 … 4 5 6 … 20 */
const pageItems = computed(() => {
  if (props.pages <= 7) {
    return Array.from({ length: props.pages }, (_, index) => index + 1)
  }
  const visible = new Set([1, props.pages, props.page - 1, props.page, props.page + 1])
  const numbers = [...visible]
    .filter((value) => value >= 1 && value <= props.pages)
    .sort((a, b) => a - b)

  const items = []
  let previous = 0
  for (const number of numbers) {
    if (number - previous > 1) items.push(`gap-${number}`)
    items.push(number)
    previous = number
  }
  return items
})

function go(page) {
  if (props.disabled || page < 1 || page > props.pages || page === props.page) return
  emit('change', page)
}
</script>

<template>
  <nav v-if="pages > 1" class="pager" aria-label="任务分页">
    <p class="pager__range">
      第 {{ rangeStart }}–{{ rangeEnd }} 项
      <span aria-hidden="true">·</span>
      共 {{ total }} 项
    </p>

    <div class="pager__controls">
      <button
        class="pager__step"
        type="button"
        aria-label="上一页"
        :disabled="disabled || page <= 1"
        @click="go(page - 1)"
      >
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <path
            d="m14.5 6-6 6 6 6"
            fill="none"
            stroke="currentColor"
            stroke-width="1.9"
            stroke-linecap="round"
            stroke-linejoin="round"
          />
        </svg>
      </button>

      <template v-for="item in pageItems" :key="item">
        <span v-if="typeof item === 'string'" class="pager__gap" aria-hidden="true">…</span>
        <button
          v-else
          class="pager__page"
          :class="{ 'is-active': item === page }"
          type="button"
          :aria-current="item === page ? 'page' : undefined"
          :aria-label="`第 ${item} 页`"
          :disabled="disabled"
          @click="go(item)"
        >
          {{ item }}
        </button>
      </template>

      <button
        class="pager__step"
        type="button"
        aria-label="下一页"
        :disabled="disabled || page >= pages"
        @click="go(page + 1)"
      >
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <path
            d="m9.5 6 6 6-6 6"
            fill="none"
            stroke="currentColor"
            stroke-width="1.9"
            stroke-linecap="round"
            stroke-linejoin="round"
          />
        </svg>
      </button>
    </div>
  </nav>
</template>
