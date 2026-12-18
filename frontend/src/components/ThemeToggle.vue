<script setup lang="ts">
import { computed } from 'vue';

import { useTheme } from '../theme';

const { themeMode, toggleTheme } = useTheme();
const isDark = computed(() => themeMode.value === 'dark');
const actionLabel = computed(() => (isDark.value ? '切换到明亮模式' : '切换到暗夜模式'));
</script>

<template>
  <button
    type="button"
    class="theme-toggle"
    :title="actionLabel"
    :aria-label="actionLabel"
    :aria-pressed="!isDark"
    @click="toggleTheme"
  >
    <span class="theme-toggle__track">
      <span class="theme-toggle__thumb" :class="{ 'is-light': !isDark }">
        <svg v-if="isDark" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
          <path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8Z" />
        </svg>
        <svg
          v-else
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="2.2"
          stroke-linecap="round"
          aria-hidden="true"
        >
          <circle cx="12" cy="12" r="4.2" fill="currentColor" stroke="none" />
          <path
            d="M12 2.5v2.2M12 19.3v2.2M4.9 4.9l1.6 1.6M17.5 17.5l1.6 1.6M2.5 12h2.2M19.3 12h2.2M4.9 19.1l1.6-1.6M17.5 6.5l1.6-1.6"
          />
        </svg>
      </span>
    </span>
    <span class="theme-toggle__label">{{ isDark ? '暗夜' : '明亮' }}</span>
  </button>
</template>
