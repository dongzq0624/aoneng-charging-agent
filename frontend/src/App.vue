<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue';

import { clearSession, readSession, saveSession } from './auth';
import AdvisorPage from './components/AdvisorPage.vue';
import CapacityPage from './components/CapacityPage.vue';
import HomePage from './components/HomePage.vue';
import type { AuthSession } from './types';

const path = ref(window.location.pathname);
const session = ref<AuthSession | null>(readSession());

function navigate(nextPath: string) {
  window.history.pushState({}, '', nextPath);
  path.value = nextPath;
}

function updatePath() {
  path.value = window.location.pathname;
}

onMounted(() => window.addEventListener('popstate', updatePath));
onBeforeUnmount(() => window.removeEventListener('popstate', updatePath));

function authenticated(nextSession: AuthSession, continueToAdvisor = false) {
  saveSession(nextSession);
  session.value = nextSession;
  if (continueToAdvisor) navigate('/advisor');
}

function logout() {
  clearSession();
  session.value = null;
  if (path.value === '/advisor') navigate('/');
}

function sessionExpired() {
  clearSession();
  session.value = null;
  navigate('/');
}
</script>

<template>
  <AdvisorPage
    v-if="path === '/advisor' && session"
    :session="session"
    @back="navigate('/')"
    @session-expired="sessionExpired"
  />
  <CapacityPage v-else-if="path === '/capacity'" @back="navigate('/')" />
  <HomePage
    v-else
    :session="session"
    :initial-auth-open="path === '/advisor'"
    @authenticated="authenticated"
    @logout="logout"
    @consult="navigate('/advisor')"
  />
</template>
