<script setup lang="ts">
import { computed, ref } from 'vue';
import { FilePdfOutlined } from '@ant-design/icons-vue';

import {
  formatCategoryLabel,
  formatChargerStatus,
  formatPeriodLabel,
  formatTicketStatus,
} from '../categoryLabels';
import type { AdditionalInfo, ChatMessage, DocSource, Station } from '../types';
import MarkdownMessage from './MarkdownMessage.vue';

const props = defineProps<{
  message: ChatMessage;
}>();

const emit = defineEmits<{
  (event: 'source-click', source: DocSource): void;
}>();

const info = computed<AdditionalInfo[]>(() => props.message.additionalInfo ?? []);

const sources = computed<DocSource[]>(() =>
  info.value
    .filter(
      (item): item is Extract<AdditionalInfo, { type: 'doc_sources' }> =>
        item.type === 'doc_sources',
    )
    .flatMap((item) => item.sources),
);

const sourceRefs = computed(() =>
  sources.value.map((source, index) => ({
    sourceId: source.source_id,
    number: index + 1,
  })),
);

const chargerGroups = computed(() =>
  info.value.filter(
    (item): item is Extract<AdditionalInfo, { type: 'charger_models' }> =>
      item.type === 'charger_models',
  ),
);

const stationGroups = computed(() =>
  info.value.filter(
    (item): item is Extract<AdditionalInfo, { type: 'stations' }> => item.type === 'stations',
  ),
);

const ticketGroups = computed(() =>
  info.value.filter(
    (item): item is Extract<AdditionalInfo, { type: 'tickets' }> => item.type === 'tickets',
  ),
);

const failedImages = ref<Record<string, boolean>>({});

function markImageFailed(key: string) {
  failedImages.value = { ...failedImages.value, [key]: true };
}

function handleMarkdownSourceClick(sourceId: string) {
  const source = sources.value.find((item) => item.source_id === sourceId);
  if (source) emit('source-click', source);
}

function documentName(source: DocSource): string {
  return source.document_name || source.source_id;
}

function availableCount(station: Station) {
  return (
    station.available_chargers ??
    (station.chargers ?? []).filter((item) => item.status === 'idle').length
  );
}

function totalChargerCount(station: Station) {
  return station.total_chargers ?? (station.chargers ?? []).length;
}

function formatDateTime(value: unknown): string {
  if (value === null || value === undefined) return '';
  return String(value).slice(0, 16).replace('T', ' ');
}

function formatMoney(value: unknown): string {
  const amount = Number(value);
  return Number.isFinite(amount) ? amount.toLocaleString('zh-CN') : String(value ?? '');
}
</script>

<template>
  <div>
    <MarkdownMessage
      :content="message.content"
      :source-refs="sourceRefs"
      @source-click="handleMarkdownSourceClick"
    />

    <div v-if="sources.length" class="source-list">
      <strong>引用来源</strong>
      <button
        v-for="(source, index) in sources"
        :key="source.source_id"
        type="button"
        @click="emit('source-click', source)"
      >
        <span>[{{ index + 1 }}]</span>
        <FilePdfOutlined />
        <span>{{ documentName(source) }}</span>
      </button>
    </div>

    <div v-if="chargerGroups.length" class="additional-products">
      <section
        v-for="(group, groupIndex) in chargerGroups"
        :key="`${group.title}-${groupIndex}`"
      >
        <h4>{{ group.title }}</h4>
        <div class="additional-product-grid">
          <article
            v-for="(model, index) in group.models"
            :key="model.id ?? index"
            class="additional-product-card"
          >
            <div class="additional-product-card__image">
              <img
                v-if="
                  model.image_url &&
                  !failedImages[String(model.id ?? index)]
                "
                :src="model.image_url"
                :alt="model.name"
                loading="lazy"
                referrerpolicy="no-referrer"
                @error="markImageFailed(String(model.id ?? index))"
              />
              <span v-else>{{ formatCategoryLabel(model.category) }}</span>
            </div>
            <div class="additional-product-card__body">
              <div class="additional-product-card__title">
                <strong>{{ model.name }}</strong>
                <span>{{ formatCategoryLabel(model.category) }}</span>
              </div>
              <p class="charger-model-code">{{ model.model_code }}</p>
              <p>{{ model.description }}</p>
              <ul>
                <li>额定功率：{{ Number(model.rated_power_kw) }} kW</li>
                <li>输出接口：{{ (model.connector_types ?? []).join(' / ') }}</li>
                <li>输入电压：{{ model.input_voltage }}</li>
                <li v-if="model.scenarios">适用场景：{{ model.scenarios }}</li>
              </ul>
              <div v-if="model.features?.length" class="charger-model-features">
                <span v-for="feature in model.features.slice(0, 4)" :key="feature">
                  {{ feature }}
                </span>
              </div>
              <small
                v-if="model.reference_price !== null && model.reference_price !== undefined"
              >
                参考价格：¥{{ formatMoney(model.reference_price) }} 起
              </small>
            </div>
          </article>
        </div>
      </section>
    </div>

    <div v-if="stationGroups.length" class="additional-policies">
      <section
        v-for="(group, groupIndex) in stationGroups"
        :key="`${group.title}-${groupIndex}`"
      >
        <h4>{{ group.title }}</h4>
        <div class="station-card-grid">
          <article
            v-for="(station, index) in group.stations"
            :key="station.id ?? index"
            class="station-card"
          >
            <div class="station-card__top">
              <div>
                <strong>{{ station.name }}</strong>
                <span>{{ station.city }} · {{ station.address }}</span>
              </div>
              <em class="station-card__hours">{{ station.open_hours }}</em>
            </div>
            <div class="station-card__meta">
              <span>空闲桩：{{ availableCount(station) }}</span>
              <span>总桩数：{{ totalChargerCount(station) }}</span>
            </div>
            <div v-if="(station.chargers ?? []).length" class="station-charger-list">
              <span
                v-for="charger in station.chargers ?? []"
                :key="charger.id"
                :class="['charger-pill', `charger-pill--${charger.status}`]"
              >
                {{ charger.charger_code }} · {{ charger.connector_type }} ·
                {{ Number(charger.max_power_kw) }}kW · {{ formatChargerStatus(charger.status) }}
              </span>
            </div>
            <table v-if="(station.tariffs ?? []).length" class="station-tariff-table">
              <thead>
                <tr><th>时段</th><th>时间</th><th>电费</th><th>服务费</th></tr>
              </thead>
              <tbody>
                <tr v-for="tariff in station.tariffs ?? []" :key="tariff.id">
                  <td>{{ formatPeriodLabel(tariff.period) }}</td>
                  <td>{{ tariff.time_range }}</td>
                  <td>¥{{ Number(tariff.electricity_fee).toFixed(2) }}/度</td>
                  <td>¥{{ Number(tariff.service_fee).toFixed(2) }}/度</td>
                </tr>
              </tbody>
            </table>
          </article>
        </div>
      </section>
    </div>

    <div v-if="ticketGroups.length" class="additional-policies">
      <section
        v-for="(group, groupIndex) in ticketGroups"
        :key="`${group.title}-${groupIndex}`"
      >
        <h4>{{ group.title }}</h4>
        <div class="policy-card-grid">
          <article
            v-for="(ticket, index) in group.tickets"
            :key="ticket.ticket_no ?? index"
            class="policy-card"
          >
            <div class="policy-card__top">
              <div>
                <strong>{{ ticket.station_name || '充电站' }}</strong>
                <span v-if="ticket.ticket_no">{{ ticket.ticket_no }}</span>
              </div>
              <em :class="['policy-status', `policy-status--${ticket.status || 'submitted'}`]">
                {{ formatTicketStatus(ticket.status) }}
              </em>
            </div>
            <dl>
              <div><dt>充电桩编号</dt><dd>{{ ticket.charger_code || '未填写' }}</dd></div>
              <div><dt>故障码</dt><dd>{{ ticket.fault_code || '无' }}</dd></div>
              <div><dt>故障现象</dt><dd>{{ ticket.symptom || '—' }}</dd></div>
              <div v-if="ticket.contact_phone">
                <dt>联系电话</dt><dd>{{ ticket.contact_phone }}</dd>
              </div>
              <div v-if="ticket.created_at">
                <dt>提交时间</dt><dd>{{ formatDateTime(ticket.created_at) }}</dd>
              </div>
            </dl>
          </article>
        </div>
      </section>
    </div>
  </div>
</template>
