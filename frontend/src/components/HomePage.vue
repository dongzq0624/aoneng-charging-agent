<script setup lang="ts">
import { ref, watch } from 'vue';
import { Alert, Button, Empty, Modal, Skeleton } from 'ant-design-vue';
import {
  ArrowRightOutlined,
  CheckCircleOutlined,
  CustomerServiceOutlined,
  LoginOutlined,
  ThunderboltFilled,
  ThunderboltOutlined,
} from '@ant-design/icons-vue';

import { listChargerModels } from '../api';
import { formatCategoryLabel } from '../categoryLabels';
import type { AuthSession, ChargerCategory, ChargerModel, ChargerStandard } from '../types';
import AuthModal from './AuthModal.vue';
import AboutPage from './AboutPage.vue';
import CapacityPage from './CapacityPage.vue';
import CasesPage from './CasesPage.vue';
import ProductCard from './ProductCard.vue';
import ThemeToggle from './ThemeToggle.vue';

type CategoryFilter = ChargerCategory | 'all';
type MainTab = 'products' | 'about' | 'capacity' | 'cases' | 'contact';

const STANDARD_OPTIONS: Array<{ label: ChargerStandard; value: ChargerStandard }> = [
  { label: '国标', value: '国标' },
  { label: '欧标', value: '欧标' },
  { label: '美标', value: '美标' },
];

const CATEGORY_OPTIONS: Array<{ label: string; value: CategoryFilter }> = [
  { label: '全部产品', value: 'all' },
  { label: '交流桩', value: '交流桩' },
  { label: '直流桩', value: '直流桩' },
  { label: '大功率柔性群充', value: '大功率柔性群充' },
  { label: '智慧储充系统', value: '智慧储充系统' },
];

const props = defineProps<{
  session: AuthSession | null;
  initialAuthOpen?: boolean;
  initialTab?: MainTab;
}>();

const emit = defineEmits<{
  (event: 'authenticated', session: AuthSession, continueToAdvisor?: boolean): void;
  (event: 'logout'): void;
  (event: 'consult'): void;
  (event: 'tab-change', tab: MainTab): void;
}>();

const activeTab = ref<MainTab>(props.initialTab ?? 'products');
const standard = ref<ChargerStandard>('国标');
const category = ref<CategoryFilter>('all');
const products = ref<ChargerModel[]>([]);
const loading = ref(true);
const error = ref<string | null>(null);
const authOpen = ref(Boolean(props.initialAuthOpen));
const consultAfterLogin = ref(Boolean(props.initialAuthOpen));
const selectedProduct = ref<ChargerModel | null>(null);
const reloadKey = ref(0);

watch(
  [standard, category, reloadKey],
  ([currentStandard, currentCategory], _previous, onCleanup) => {
    const controller = new AbortController();
    loading.value = true;
    error.value = null;
    listChargerModels(currentStandard, currentCategory, controller.signal)
      .then((data) => {
        products.value = data;
      })
      .catch((reason) => {
        if (reason instanceof DOMException && reason.name === 'AbortError') return;
        error.value = reason instanceof Error ? reason.message : '产品加载失败';
      })
      .finally(() => {
        if (!controller.signal.aborted) loading.value = false;
      });
    onCleanup(() => controller.abort());
  },
  { immediate: true },
);

watch(
  () => props.initialTab,
  (tab) => {
    if (tab) activeTab.value = tab;
  },
);

function switchTab(tab: MainTab) {
  const changed = activeTab.value !== tab;
  activeTab.value = tab;
  if (changed) emit('tab-change', tab);
  window.scrollTo({ top: 0, behavior: 'smooth' });
}

function changeStandard(nextStandard: ChargerStandard) {
  if (standard.value === nextStandard) return;
  standard.value = nextStandard;
  category.value = 'all';
}

function openAuth(continueToAdvisor = false) {
  consultAfterLogin.value = continueToAdvisor;
  authOpen.value = true;
}

function consult() {
  if (props.session) {
    emit('consult');
    return;
  }
  openAuth(true);
}

function authenticated(nextSession: AuthSession) {
  const shouldOpenAdvisor = consultAfterLogin.value || Boolean(props.initialAuthOpen);
  emit('authenticated', nextSession, shouldOpenAdvisor);
  authOpen.value = false;
  consultAfterLogin.value = false;
}

function cancelAuth() {
  authOpen.value = false;
  consultAfterLogin.value = false;
}

function formatPrice(value: number | string | null): string {
  const amount = Number(value ?? 0);
  return Number.isFinite(amount) ? amount.toLocaleString('zh-CN') : String(value ?? '');
}
</script>

<template>
  <div class="page-shell">
    <header class="site-header">
      <div class="site-header__inner">
        <a class="brand" href="/" aria-label="奥能电源首页">
          <img class="brand__logo" src="/logo.webp" alt="奥能电源" />
        </a>
        <nav class="site-nav" aria-label="主导航">
          <a
            :class="{ 'is-active': activeTab === 'products' }"
            href="#products"
            @click.prevent="switchTab('products')"
          >
            充电桩产品
          </a>
          <a
            :class="{ 'is-active': activeTab === 'about' }"
            href="#about"
            @click.prevent="switchTab('about')"
          >
            走进奥能
          </a>
          <a
            :class="{ 'is-active': activeTab === 'capacity' }"
            href="#capacity"
            @click.prevent="switchTab('capacity')"
          >
            容量测算
          </a>
          <a
            :class="{ 'is-active': activeTab === 'cases' }"
            href="#cases"
            @click.prevent="switchTab('cases')"
          >
            项目案例
          </a>
          <a
            :class="{ 'is-active': activeTab === 'contact' }"
            href="#contact"
            @click.prevent="switchTab('contact')"
          >
            联系我们
          </a>
        </nav>
        <div class="site-actions">
          <ThemeToggle />
          <template v-if="session">
            <span class="user-name">{{ session.user.displayName || session.user.username }}</span>
            <Button type="text" @click="emit('logout')">退出</Button>
          </template>
          <Button v-else type="text" @click="openAuth()">
            <LoginOutlined /> <span>登录</span>
          </Button>
        </div>
      </div>
    </header>

    <main>
      <section v-if="activeTab === 'products'" class="intro-band">
        <div class="intro-band__content">
          <span class="hero-eyebrow">
            <ThunderboltOutlined /> 智慧充电 · 全场景产品矩阵
          </span>
          <h1>
            选对充电桩，<br />
            <em>让每一次补能更省心</em>
          </h1>
          <p>
            覆盖交流桩、直流桩、大功率柔性群充与智慧储充系统，按场景为您匹配合适功率与接口。
            智能助手随时提供选型、找桩、电价查询与故障报修服务。
          </p>
          <div class="hero-actions">
            <Button type="primary" size="large" @click="consult">
              <CustomerServiceOutlined /> <span>让助手帮我选</span>
            </Button>
            <a class="hero-link" href="#products">
              探索全系产品 <ArrowRightOutlined />
            </a>
            <a class="hero-link" href="#capacity" @click.prevent="switchTab('capacity')">
              容量测算 <ArrowRightOutlined />
            </a>
          </div>
          <div class="hero-stats">
            <div><strong>52<small>+</small></strong><span>在售型号</span></div>
            <div><strong>4</strong><span>大产品系列</span></div>
            <div><strong>7×24</strong><span>智能服务</span></div>
          </div>
        </div>
        <div class="hero-visual" aria-hidden="true">
          <div class="energy-ring energy-ring--3" />
          <div class="energy-ring energy-ring--2" />
          <div class="energy-ring energy-ring--1" />
          <div class="energy-core">
            <span class="energy-core__bolt"><ThunderboltFilled /></span>
            <span class="energy-core__label">POWER</span>
          </div>
          <div class="hero-float-card hero-float-card--top">
            <ThunderboltOutlined /> 800kW 液冷超充
          </div>
          <div class="hero-float-card hero-float-card--bottom">
            <CheckCircleOutlined /> 智能选型 · 一键报修
          </div>
        </div>
      </section>

      <section v-if="activeTab === 'products'" id="products" class="products-section">
        <div class="products-heading">
          <div>
            <h2>充电桩产品</h2>
            <p>根据安装场景和功率需求选择合适型号</p>
          </div>
          <span>{{ loading ? '正在加载' : `共 ${products.length} 款产品` }}</span>
        </div>
        <div class="standard-filter" role="tablist" aria-label="按充电桩标准筛选">
          <span class="standard-filter__label">国际标准</span>
          <button
            v-for="option in STANDARD_OPTIONS"
            :key="option.value"
            class="standard-chip"
            :class="{ 'is-active': option.value === standard }"
            type="button"
            role="tab"
            :aria-selected="option.value === standard"
            @click="changeStandard(option.value)"
          >
            {{ option.label }}
          </button>
        </div>
        <div class="category-filter" role="tablist" aria-label="按充电桩类型筛选">
          <button
            v-for="option in CATEGORY_OPTIONS"
            :key="option.value"
            class="category-chip"
            :class="{ 'is-active': option.value === category }"
            type="button"
            role="tab"
            :aria-selected="option.value === category"
            @click="category = option.value"
          >
            {{ option.label }}
          </button>
        </div>

        <Alert
          v-if="error"
          class="products-alert"
          type="error"
          show-icon
          message="产品加载失败"
          :description="error"
        >
          <template #action>
            <Button @click="reloadKey += 1">重新加载</Button>
          </template>
        </Alert>

        <div v-if="loading" class="product-grid" aria-label="产品加载中">
          <div v-for="index in 6" :key="index" class="product-skeleton">
            <Skeleton active />
          </div>
        </div>
        <div v-else-if="products.length" class="product-grid">
          <ProductCard
            v-for="product in products"
            :key="product.id"
            :product="product"
            @view="selectedProduct = $event"
          />
        </div>
        <Empty v-else description="该类型暂时没有可展示的产品" />
      </section>

      <AboutPage v-if="activeTab === 'about'" />
      <CapacityPage v-if="activeTab === 'capacity'" />
      <CasesPage v-if="activeTab === 'cases'" />

      <section v-if="activeTab === 'contact'" id="contact" class="contact-section">
        <div class="contact-card">
          <div class="contact-card__head">
            <span class="contact-card__icon"><CustomerServiceOutlined /></span>
            <div>
              <h2>联系我们</h2>
              <p>售前选型、商务合作与售后服务，欢迎随时联系奥能电源</p>
            </div>
          </div>
          <div class="contact-grid">
            <div class="contact-item">
              <span>总机</span>
              <strong>0571-8896 6622 / 0571-8797 6327</strong>
            </div>
            <div class="contact-item">
              <span>商务部</span>
              <strong>18969902256</strong>
            </div>
            <div class="contact-item">
              <span>海外事业部</span>
              <strong>0571-8738 3609</strong>
            </div>
            <div class="contact-item">
              <span>售后专线</span>
              <strong>400 880 9072</strong>
            </div>
            <div class="contact-item">
              <span>邮箱</span>
              <strong>market@on-eps.com</strong>
            </div>
            <div class="contact-item">
              <span>网址</span>
              <strong>www.aonenhgz.com</strong>
            </div>
            <div class="contact-item">
              <span>总部</span>
              <strong>杭州市拱墅区侯圣街99号4幢15楼</strong>
            </div>
            <div class="contact-item">
              <span>制造基地</span>
              <strong>杭州市余杭区仁和街道奉欣路96号</strong>
            </div>
          </div>
        </div>
      </section>
    </main>

    <footer class="site-footer">产品参数与价格仅供参考，具体以交付配置和实际订单为准。</footer>

    <AuthModal :open="authOpen" @cancel="cancelAuth" @success="authenticated" />

    <Modal
      :open="selectedProduct !== null"
      :title="selectedProduct?.name"
      :width="660"
      @cancel="selectedProduct = null"
    >
      <template #footer>
        <Button @click="selectedProduct = null">关闭</Button>
        <Button type="primary" @click="consult">咨询助手</Button>
      </template>
      <div v-if="selectedProduct" class="product-detail">
        <div v-if="selectedProduct.image_url" class="product-detail__hero">
          <img :src="selectedProduct.image_url" :alt="selectedProduct.name" />
        </div>
        <p>{{ selectedProduct.description }}</p>
        <dl class="product-detail__specs">
          <div><dt>型号编码</dt><dd>{{ selectedProduct.model_code }}</dd></div>
          <div><dt>充电类型</dt><dd>{{ formatCategoryLabel(selectedProduct.category) }}</dd></div>
          <div><dt>额定功率</dt><dd>{{ Number(selectedProduct.rated_power_kw) }} kW</dd></div>
          <div><dt>输出接口</dt><dd>{{ selectedProduct.connector_types.join(' / ') }}</dd></div>
          <div><dt>输入电压</dt><dd>{{ selectedProduct.input_voltage }}</dd></div>
          <div><dt>防护等级</dt><dd>{{ selectedProduct.ip_rating || '—' }}</dd></div>
          <div><dt>适用场景</dt><dd>{{ selectedProduct.scenarios || '—' }}</dd></div>
          <div><dt>参考价格</dt><dd>¥{{ formatPrice(selectedProduct.reference_price) }} 起</dd></div>
        </dl>
        <h4>产品亮点</h4>
        <ul class="product-detail__features">
          <li v-for="item in selectedProduct.features" :key="item">{{ item }}</li>
        </ul>
      </div>
    </Modal>
  </div>
</template>
