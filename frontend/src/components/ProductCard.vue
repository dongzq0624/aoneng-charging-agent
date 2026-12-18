<script setup lang="ts">
import { computed, ref } from 'vue';
import { ApiOutlined, CheckCircleOutlined, RightOutlined } from '@ant-design/icons-vue';

import { formatCategoryLabel } from '../categoryLabels';
import type { ChargerModel } from '../types';

const props = defineProps<{
  product: ChargerModel;
}>();

const emit = defineEmits<{
  (event: 'view', product: ChargerModel): void;
}>();

const imageFailed = ref(false);
const powerText = computed(() => {
  const power = Number(props.product.rated_power_kw);
  return Number.isFinite(power) ? Number(power.toFixed(1)) : 0;
});

function formatPrice(value: number | string | null): string {
  const amount = Number(value ?? 0);
  return Number.isFinite(amount) ? amount.toLocaleString('zh-CN') : String(value ?? '');
}
</script>

<template>
  <article class="product-card">
    <div class="product-card__media">
      <img
        v-if="!imageFailed && product.image_url"
        :src="product.image_url"
        :alt="product.name"
        loading="lazy"
        referrerpolicy="no-referrer"
        @error="imageFailed = true"
      />
      <span v-else>{{ formatCategoryLabel(product.category) }}</span>
      <span class="product-card__category">{{ formatCategoryLabel(product.category) }}</span>
      <span class="product-card__power">{{ powerText }}<small>kW</small></span>
    </div>
    <div class="product-card__body">
      <h3 :title="product.name">{{ product.name }}</h3>
      <p class="product-card__code">
        {{ product.model_code }} · {{ product.phases }} · {{ product.ip_rating || '工业级防护' }}
      </p>
      <p class="product-card__description">{{ product.description }}</p>
      <div class="product-card__specs">
        <span :title="(product.connector_types ?? []).join(' / ')">
          <ApiOutlined /> {{ (product.connector_types ?? []).join(' / ') || '标配接口' }}
        </span>
      </div>
      <ul class="product-card__highlights">
        <li v-for="feature in product.features.slice(0, 3)" :key="feature">
          <CheckCircleOutlined />
          <span>{{ feature }}</span>
        </li>
      </ul>
    </div>
    <div class="product-card__footer">
      <div class="product-card__price">
        <span>参考价格</span>
        <strong>¥{{ formatPrice(product.reference_price) }}</strong>
        <small>起</small>
      </div>
      <button class="product-card__cta" type="button" @click="emit('view', product)">
        查看详情 <RightOutlined />
      </button>
    </div>
  </article>
</template>
