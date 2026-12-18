<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue';
import {
  Alert,
  Button,
  Drawer,
  Empty,
  Input,
  Modal,
  Popconfirm,
  Spin,
  Textarea,
} from 'ant-design-vue';
import {
  ArrowLeftOutlined,
  CheckCircleOutlined,
  CustomerServiceOutlined,
  DeleteOutlined,
  EditOutlined,
  EnvironmentOutlined,
  FilePdfOutlined,
  MessageOutlined,
  PlusOutlined,
  SendOutlined,
  StopOutlined,
  ThunderboltFilled,
  ThunderboltOutlined,
  ToolOutlined,
} from '@ant-design/icons-vue';

import { attachInfoToLastAssistantMessage, normalizeAdditionalInfo } from '../additionalInfo';
import {
  ApiError,
  createChatThread,
  deleteChatThread,
  getChatHistory,
  listChatThreads,
  parseInterruptValue,
  renameChatThread,
  streamChat,
} from '../api';
import type {
  AuthSession,
  ChatMessage,
  ChatThread,
  DocSource,
  TicketInterrupt,
} from '../types';
import MarkdownMessage from './MarkdownMessage.vue';
import MessageContent from './MessageContent.vue';
import ThemeToggle from './ThemeToggle.vue';

interface SelectedSource {
  source: DocSource;
}

const QUICK_PROMPTS = [
  { icon: ThunderboltOutlined, text: '我家车位想装 7kW 交流充电桩，怎么选？' },
  { icon: EnvironmentOutlined, text: '杭州滨江附近哪里有可用快充桩？' },
  { icon: ToolOutlined, text: '充电桩显示 E02 怎么处理？' },
  { icon: FilePdfOutlined, text: '直流桩和液冷超充怎么选？' },
];

const props = defineProps<{
  session: AuthSession;
}>();

const emit = defineEmits<{
  (event: 'back'): void;
  (event: 'session-expired'): void;
}>();

const threads = ref<ChatThread[]>([]);
const activeThreadId = ref<string | null>(null);
const messages = ref<ChatMessage[]>([]);
const input = ref('');
const loadingThreads = ref(true);
const loadingMessages = ref(false);
const sending = ref(false);
const error = ref<string | null>(null);
const pendingInterrupt = ref<TicketInterrupt | null>(null);
const renamingThread = ref<ChatThread | null>(null);
const renameTitle = ref('');
const rejectReasonOpen = ref(false);
const rejectReason = ref('');
const selectedSource = ref<SelectedSource | null>(null);
const bottomRef = ref<HTMLElement | null>(null);

const userId = computed(() => props.session.user.id);

watch(
  [messages, sending],
  () => {
    void nextTick(() => {
      bottomRef.value?.scrollIntoView({ behavior: 'smooth', block: 'end' });
    });
  },
  { deep: true },
);

let disposed = false;
onBeforeUnmount(() => {
  disposed = true;
});

onMounted(() => {
  void loadInitialThreads();
});

async function loadInitialThreads() {
  loadingThreads.value = true;
  error.value = null;
  try {
    const loaded = await listChatThreads(userId.value);
    if (disposed) return;
    if (loaded.length === 0) {
      const thread = await createChatThread(userId.value);
      if (disposed) return;
      threads.value = [thread];
      activeThreadId.value = thread.id;
      messages.value = [];
      pendingInterrupt.value = null;
      return;
    }
    threads.value = loaded;
    activeThreadId.value = loaded[0].id;
    await loadMessages(loaded[0].id);
  } catch (reason) {
    if (disposed) return;
    if (isUnauthorized(reason)) {
      emit('session-expired');
      return;
    }
    error.value = reason instanceof Error ? reason.message : '会话加载失败';
  } finally {
    if (!disposed) loadingThreads.value = false;
  }
}

async function loadMessages(threadId: string) {
  loadingMessages.value = true;
  error.value = null;
  try {
    const history = await getChatHistory(userId.value, threadId);
    let nextMessages: ChatMessage[] = history.messages.map((item) => ({
      role: item.role,
      content: item.content,
      additionalInfo: normalizeAdditionalInfo(item.additional_info),
    }));
    if (!nextMessages.some((item) => item.additionalInfo?.length) && history.additional_info) {
      nextMessages = attachInfoToLastAssistantMessage(
        nextMessages,
        normalizeAdditionalInfo(history.additional_info),
      );
    }
    messages.value = nextMessages;
    pendingInterrupt.value = parseInterruptValue(history.interrupt);
  } catch (reason) {
    if (isUnauthorized(reason)) {
      emit('session-expired');
      return;
    }
    error.value = reason instanceof Error ? reason.message : '会话历史加载失败';
  } finally {
    loadingMessages.value = false;
  }
}

async function openThread(threadId: string) {
  activeThreadId.value = threadId;
  await loadMessages(threadId);
}

async function createThread() {
  const thread = await createChatThread(userId.value);
  threads.value = [thread, ...threads.value];
  activeThreadId.value = thread.id;
  messages.value = [];
  pendingInterrupt.value = null;
  return thread;
}

async function startNewThread() {
  error.value = null;
  try {
    await createThread();
  } catch (reason) {
    if (isUnauthorized(reason)) {
      emit('session-expired');
      return;
    }
    error.value = reason instanceof Error ? reason.message : '新建会话失败';
  }
}

async function renameThread() {
  const title = renameTitle.value.trim();
  if (!renamingThread.value || !title) return;
  error.value = null;
  try {
    const updated = await renameChatThread(userId.value, renamingThread.value.id, title);
    threads.value = threads.value.map((thread) =>
      thread.id === updated.id ? updated : thread,
    );
    renamingThread.value = null;
    renameTitle.value = '';
  } catch (reason) {
    if (isUnauthorized(reason)) {
      emit('session-expired');
      return;
    }
    error.value = reason instanceof Error ? reason.message : '重命名会话失败';
  }
}

async function deleteThread(threadId: string) {
  error.value = null;
  try {
    await deleteChatThread(userId.value, threadId);
    const nextThreads = threads.value.filter((thread) => thread.id !== threadId);
    threads.value = nextThreads;
    if (activeThreadId.value === threadId) {
      const nextActive = nextThreads[0];
      activeThreadId.value = nextActive?.id ?? null;
      messages.value = [];
      pendingInterrupt.value = null;
      if (nextActive) await loadMessages(nextActive.id);
    }
  } catch (reason) {
    if (isUnauthorized(reason)) {
      emit('session-expired');
      return;
    }
    error.value = reason instanceof Error ? reason.message : '删除会话失败';
  }
}

async function sendMessage(preset?: string) {
  const content = (preset ?? input.value).trim();
  if (!content || sending.value) return;
  input.value = '';
  sending.value = true;
  error.value = null;
  pendingInterrupt.value = null;
  try {
    const threadId = activeThreadId.value ?? (await createThread()).id;
    messages.value = [
      ...messages.value,
      { role: 'user', content },
      { role: 'assistant', content: '' },
    ];
    await streamChat(
      userId.value,
      threadId,
      { message: content },
      {
        onMessage: appendAssistantChunk,
        onAdditionalInfo: appendAdditionalInfo,
        onInterrupt: (interrupt) => {
          pendingInterrupt.value = interrupt;
          removeEmptyAssistantMessage();
        },
      },
    );
    threads.value = threads.value.map((thread) =>
      thread.id === threadId && thread.title === '充电咨询'
        ? { ...thread, title: content.slice(0, 20) }
        : thread,
    );
  } catch (reason) {
    if (isUnauthorized(reason)) {
      emit('session-expired');
      return;
    }
    error.value = reason instanceof Error ? reason.message : '消息发送失败';
    removeEmptyAssistantMessage();
  } finally {
    sending.value = false;
  }
}

async function submitDecision(action: 'approve' | 'reject', reason?: string) {
  if (!activeThreadId.value || sending.value) return;
  const decision =
    action === 'approve'
      ? { action: 'approve' }
      : { action: 'reject', reject_reason: reason?.trim() || '用户取消' };
  const userText = action === 'approve' ? '确认提交报修' : '取消提交报修';
  pendingInterrupt.value = null;
  sending.value = true;
  error.value = null;
  messages.value = [
    ...messages.value,
    { role: 'user', content: userText },
    { role: 'assistant', content: '' },
  ];
  try {
    await streamChat(
      userId.value,
      activeThreadId.value,
      { decision },
      {
        onMessage: appendAssistantChunk,
        onAdditionalInfo: appendAdditionalInfo,
        onInterrupt: (interrupt) => {
          pendingInterrupt.value = interrupt;
          removeEmptyAssistantMessage();
        },
      },
    );
  } catch (reason) {
    if (isUnauthorized(reason)) {
      emit('session-expired');
      return;
    }
    error.value = reason instanceof Error ? reason.message : '操作提交失败';
    removeEmptyAssistantMessage();
  } finally {
    sending.value = false;
  }
}

function confirmReject() {
  rejectReasonOpen.value = false;
  void submitDecision('reject', rejectReason.value);
}

function appendAssistantChunk(chunk: string) {
  const last = messages.value[messages.value.length - 1];
  if (last?.role === 'assistant') {
    last.content += chunk;
  }
}

function appendAdditionalInfo(raw: unknown) {
  const info = normalizeAdditionalInfo(raw);
  messages.value = attachInfoToLastAssistantMessage(messages.value, info);
}

function removeEmptyAssistantMessage() {
  const last = messages.value[messages.value.length - 1];
  if (last?.role === 'assistant' && last.content === '') {
    messages.value = messages.value.slice(0, -1);
  }
}

function handlePressEnter(event: KeyboardEvent) {
  if (!event.shiftKey) {
    event.preventDefault();
    void sendMessage();
  }
}

function openRenameModal(thread: ChatThread) {
  renamingThread.value = thread;
  renameTitle.value = thread.title;
}

function closeRenameModal() {
  renamingThread.value = null;
  renameTitle.value = '';
}

function openRejectModal() {
  rejectReason.value = '';
  rejectReasonOpen.value = true;
}

function handleSourceClick(source: DocSource) {
  selectedSource.value = { source };
}

function isUnauthorized(reason: unknown): boolean {
  return reason instanceof ApiError && reason.status === 401;
}

function formatThreadTime(value: string): string {
  if (!value) return '';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value.slice(0, 16);
  return date.toLocaleString('zh-CN', {
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  });
}

function textOf(value: unknown): string {
  if (value === null || value === undefined) return '';
  return String(value);
}

function documentName(source: DocSource): string {
  return source.document_name || source.source_id;
}

function sectionPathParts(value: unknown): string[] {
  if (Array.isArray(value)) {
    return value.map((item) => textOf(item).trim()).filter(Boolean);
  }
  return textOf(value)
    .split(/\s*[>/／|]\s*|\s{2,}/)
    .map((item) => item.trim())
    .filter(Boolean);
}
</script>

<template>
  <div class="advisor-page">
    <header class="advisor-header">
      <div class="brand">
        <span class="brand__mark"><ThunderboltFilled /></span>
        <span><strong>奥能电源</strong><small>智能助手</small></span>
      </div>
      <div>
        <ThemeToggle />
        <span>{{ props.session.user.displayName || props.session.user.username }}</span>
        <Button @click="emit('back')">
          <ArrowLeftOutlined /> <span>返回首页</span>
        </Button>
      </div>
    </header>

    <main class="advisor-workspace">
      <aside class="thread-panel">
        <Button block type="primary" @click="startNewThread">
          <PlusOutlined /> <span>新建咨询</span>
        </Button>
        <div class="thread-list">
          <Spin v-if="loadingThreads" />
          <Empty v-if="!loadingThreads && threads.length === 0" description="暂无会话" />
          <div
            v-for="thread in threads"
            :key="thread.id"
            class="thread-item"
            :class="{ 'is-active': thread.id === activeThreadId }"
          >
            <button type="button" @click="openThread(thread.id)">
              <MessageOutlined />
              <span class="thread-text">
                <strong>{{ thread.title }}</strong>
                <small>{{ formatThreadTime(thread.created_at) }}</small>
              </span>
            </button>
            <div class="thread-actions">
              <Button type="text" size="small" @click="openRenameModal(thread)">
                <EditOutlined />
              </Button>
              <Popconfirm
                title="删除会话"
                description="删除后会同时清理该会话的历史状态。"
                ok-text="删除"
                cancel-text="取消"
                @confirm="deleteThread(thread.id)"
              >
                <Button type="text" danger size="small">
                  <DeleteOutlined />
                </Button>
              </Popconfirm>
            </div>
          </div>
        </div>
      </aside>

      <section class="chat-panel">
        <Alert v-if="error" class="chat-alert" type="error" show-icon :message="error" />
        <div class="chat-scroll">
          <div v-if="loadingMessages" class="chat-loading"><Spin /></div>
          <div v-else-if="messages.length === 0" class="chat-empty">
            <div class="chat-empty__orb"><CustomerServiceOutlined /></div>
            <span class="chat-empty__eyebrow">AONENG AI COPILOT</span>
            <h1>你好，我是奥能电源智能助手</h1>
            <p>可以帮您选充电桩、找充电站、查电价或处理故障报修。告诉我您的使用场景或遇到的问题即可。</p>
            <div class="quick-prompts">
              <button
                v-for="prompt in QUICK_PROMPTS"
                :key="prompt.text"
                class="quick-prompt"
                type="button"
                :disabled="sending"
                @click="sendMessage(prompt.text)"
              >
                <component :is="prompt.icon" />
                {{ prompt.text }}
              </button>
            </div>
          </div>
          <template v-else>
            <div
              v-for="(message, index) in messages"
              :key="`${message.role}-${index}`"
              class="chat-message"
              :class="`chat-message--${message.role}`"
            >
              <div>
                <MessageContent
                  v-if="message.content"
                  :message="message"
                  @source-click="handleSourceClick"
                />
                <template v-else>正在整理回复...</template>
              </div>
            </div>
          </template>

          <div v-if="pendingInterrupt" class="plan-interrupt">
            <div class="plan-interrupt__header">
              <div>
                <span>报修确认</span>
                <h3>{{ pendingInterrupt.confirm_info }}</h3>
              </div>
              <ThunderboltOutlined />
            </div>
            <div class="ticket-draft">
              <dl>
                <div><dt>站点名称</dt><dd>{{ textOf(pendingInterrupt.ticket.station_name) || '未填写' }}</dd></div>
                <div><dt>充电桩编号</dt><dd>{{ textOf(pendingInterrupt.ticket.charger_code) || '未填写' }}</dd></div>
                <div><dt>故障码</dt><dd>{{ textOf(pendingInterrupt.ticket.fault_code) || '无' }}</dd></div>
                <div><dt>故障现象</dt><dd>{{ textOf(pendingInterrupt.ticket.symptom) || '未填写' }}</dd></div>
                <div v-if="pendingInterrupt.ticket.contact_phone">
                  <dt>联系电话</dt><dd>{{ textOf(pendingInterrupt.ticket.contact_phone) }}</dd>
                </div>
              </dl>
            </div>
            <div class="plan-actions">
              <Button
                type="primary"
                :loading="sending"
                :disabled="!pendingInterrupt.action.includes('approve')"
                @click="submitDecision('approve')"
              >
                <CheckCircleOutlined /> <span>确认提交报修</span>
              </Button>
              <Button
                danger
                :disabled="sending || !pendingInterrupt.action.includes('reject')"
                @click="openRejectModal"
              >
                <StopOutlined /> <span>取消</span>
              </Button>
            </div>
          </div>
          <div ref="bottomRef" />
        </div>
        <div class="chat-composer">
          <Textarea
            v-model:value="input"
            :auto-size="{ minRows: 1, maxRows: 4 }"
            placeholder="描述您的需求，例如：我家车位想装一个 7kW 充电桩 / 杭州哪里有空闲快充桩 / 设备显示 E02 怎么处理"
            :disabled="sending"
            @press-enter="handlePressEnter"
          />
          <Button type="primary" :loading="sending" @click="sendMessage()">
            <SendOutlined /> <span>发送</span>
          </Button>
        </div>
      </section>
    </main>

    <Modal
      :open="renamingThread !== null"
      title="重命名会话"
      ok-text="保存"
      cancel-text="取消"
      @ok="renameThread"
      @cancel="closeRenameModal"
    >
      <Input
        v-model:value="renameTitle"
        :maxlength="80"
        placeholder="请输入会话名称"
        @press-enter="renameThread"
      />
    </Modal>

    <Modal
      :open="rejectReasonOpen"
      title="取消提交报修"
      ok-text="确认取消"
      cancel-text="返回"
      @ok="confirmReject"
      @cancel="rejectReasonOpen = false"
    >
      <Textarea
        v-model:value="rejectReason"
        :auto-size="{ minRows: 3, maxRows: 5 }"
        :maxlength="200"
        show-count
        placeholder="可填写取消原因（选填）"
      />
    </Modal>

    <Drawer
      :open="selectedSource !== null"
      title="手册引用"
      :width="680"
      @close="selectedSource = null"
    >
      <div v-if="selectedSource" class="clause-source-detail">
        <div class="clause-source-header">
          <FilePdfOutlined />
          <div>
            <h3>{{ documentName(selectedSource.source) }}</h3>
            <dl v-if="sectionPathParts(selectedSource.source.section_path).length">
              <div>
                <dt>章节</dt>
                <dd>
                  <div class="section-path">
                    <span
                      v-for="(part, index) in sectionPathParts(selectedSource.source.section_path)"
                      :key="`${part}-${index}`"
                    >
                      {{ part }}
                    </span>
                  </div>
                </dd>
              </div>
            </dl>
          </div>
        </div>
        <div v-if="selectedSource.source.content" class="clause-source-content">
          <MarkdownMessage :content="selectedSource.source.content" />
        </div>
      </div>
    </Drawer>
  </div>
</template>
