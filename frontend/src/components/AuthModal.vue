<script setup lang="ts">
import { reactive, ref, watch } from 'vue';
import { Form, Input, Modal } from 'ant-design-vue';
import { LockOutlined, UserOutlined } from '@ant-design/icons-vue';

import { DEFAULT_SESSION } from '../auth';
import type { AuthSession } from '../types';

const props = defineProps<{
  open: boolean;
}>();

const emit = defineEmits<{
  (event: 'cancel'): void;
  (event: 'success', session: AuthSession): void;
}>();

const formState = reactive({
  username: 'aoneng',
  password: '123456',
});
const errorField = ref<'username' | 'password' | null>(null);
const errorMessage = ref('');

watch(
  () => props.open,
  (isOpen) => {
    if (!isOpen) return;
    formState.username = 'aoneng';
    formState.password = '123456';
    errorField.value = null;
    errorMessage.value = '';
  },
);

function submit() {
  const username = formState.username.trim();
  if (!username) {
    errorField.value = 'username';
    errorMessage.value = '请输入用户名';
    return;
  }
  if (!formState.password) {
    errorField.value = 'password';
    errorMessage.value = '请输入密码';
    return;
  }
  if (formState.password.length < 6) {
    errorField.value = 'password';
    errorMessage.value = '密码至少需要 6 位';
    return;
  }
  errorField.value = null;
  errorMessage.value = '';
  emit('success', {
    ...DEFAULT_SESSION,
    user: {
      ...DEFAULT_SESSION.user,
      username,
      displayName: username === 'aoneng' ? '奥能车主' : username,
      email: `${username}@example.com`,
    },
  });
}
</script>

<template>
  <Modal
    :open="open"
    :footer="null"
    :width="420"
    :destroy-on-close="true"
    centered
    @cancel="emit('cancel')"
  >
    <div class="auth-modal__header">
      <h2>欢迎来到奥能电源</h2>
      <p>登录后可使用智能充电助手服务</p>
    </div>
    <Form
      layout="vertical"
      :model="formState"
      :required-mark="false"
      @submit.prevent="submit"
    >
      <Form.Item
        label="用户名"
        :validate-status="errorField === 'username' ? 'error' : undefined"
        :help="errorField === 'username' ? errorMessage : undefined"
      >
        <Input
          v-model:value="formState.username"
          size="large"
          placeholder="请输入用户名"
          autocomplete="username"
          @press-enter="submit"
        >
          <template #prefix><UserOutlined /></template>
        </Input>
      </Form.Item>
      <Form.Item
        label="密码"
        :validate-status="errorField === 'password' ? 'error' : undefined"
        :help="errorField === 'password' ? errorMessage : undefined"
      >
        <Input
          v-model:value="formState.password"
          type="password"
          size="large"
          placeholder="请输入密码"
          autocomplete="current-password"
          @press-enter="submit"
        >
          <template #prefix><LockOutlined /></template>
        </Input>
      </Form.Item>
      <button class="auth-submit" type="button" @click="submit">登录</button>
    </Form>
  </Modal>
</template>
