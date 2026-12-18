<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue';
import { Alert, Button, Drawer, InputNumber, Spin } from 'ant-design-vue';
import {
  ArrowLeftOutlined,
  ArrowRightOutlined,
  CheckCircleOutlined,
  SafetyCertificateOutlined,
  ThunderboltFilled,
  ThunderboltOutlined,
} from '@ant-design/icons-vue';

import { ApiError, calculateCapacity, listCapacityScenarios } from '../api';
import type {
  CapacityCalculationResponse,
  CapacityScenarioConfig,
  CapacityScheme,
  TransformerType,
} from '../types';
import ThemeToggle from './ThemeToggle.vue';

const emit = defineEmits<{
  (event: 'back'): void;
}>();

const MAX_POWER_TIERS = 3;
const POWER_PRESETS = [7, 11, 22, 60, 120, 240, 480];
const DEFAULT_SCENE_POWERS: Record<string, number[]> = {
  residential: [22, 7],
  mall: [22, 7],
  public_station: [120, 60],
  highway: [240, 120],
};

const scenarios = ref<CapacityScenarioConfig[]>([]);
const loadingScenarios = ref(true);
const calculating = ref(false);
const error = ref<string | null>(null);
const fieldErrors = ref<Record<string, string>>({});
const result = ref<CapacityCalculationResponse | null>(null);
const activeSchemeIndex = ref(0);
const selectedCode = ref('residential');
const transformerType = ref<TransformerType>('dedicated');
const transformerCapacity = ref<number | undefined>(630);
const fixedLoad = ref<number | undefined>(0);
const parkingSpaceCount = ref<number | undefined>(100);
const chargerPowers = ref<number[]>([]);
const customPower = ref<number | undefined>(undefined);
const advancedOpen = ref(false);
const traceDrawerOpen = ref(false);
const overrides = reactive({
  simultaneity_factor: 0.6,
  power_factor: 0.95,
  load_rate: 0.8,
  charger_efficiency: 0.95,
});
let requestController: AbortController | null = null;

const activeScenario = computed(
  () => scenarios.value.find((item) => item.code === selectedCode.value) ?? scenarios.value[0] ?? null,
);
const activeScheme = computed<CapacityScheme | null>(
  () => result.value?.schemes[activeSchemeIndex.value] ?? null,
);

function resetOverrides() {
  const scene = activeScenario.value;
  if (!scene) return;
  overrides.simultaneity_factor = scene.simultaneity_factor;
  overrides.power_factor = scene.power_factor;
  overrides.load_rate = scene.load_rate;
  overrides.charger_efficiency = scene.charger_efficiency;
}

function defaultPowersForScene(scene: CapacityScenarioConfig): number[] {
  const preset = DEFAULT_SCENE_POWERS[scene.code];
  if (preset) return [...preset];
  return [scene.default_charger_power_kw];
}

function selectScenario(scene: CapacityScenarioConfig) {
  selectedCode.value = scene.code;
  chargerPowers.value = defaultPowersForScene(scene);
  resetOverrides();
  fieldErrors.value = {};
  runCalculation();
}

function removePower(power: number) {
  chargerPowers.value = chargerPowers.value.filter((item) => item !== power);
  if (fieldErrors.value.charger_powers_kw) {
    fieldErrors.value = { ...fieldErrors.value, charger_powers_kw: '' };
  }
}

function togglePresetPower(power: number) {
  if (chargerPowers.value.includes(power)) {
    removePower(power);
    return;
  }
  if (chargerPowers.value.length >= MAX_POWER_TIERS) {
    fieldErrors.value = {
      ...fieldErrors.value,
      charger_powers_kw: `最多选择 ${MAX_POWER_TIERS} 种不同功率档位`,
    };
    return;
  }
  chargerPowers.value = [...chargerPowers.value, power].sort((a, b) => b - a);
}

function addCustomPower() {
  const value = Number(customPower.value);
  if (!Number.isFinite(value) || value <= 0) {
    fieldErrors.value = { ...fieldErrors.value, charger_powers_kw: '请输入大于 0 的自定义功率' };
    return;
  }
  if (value > 5000) {
    fieldErrors.value = { ...fieldErrors.value, charger_powers_kw: '单桩功率不能超过 5000 kW' };
    return;
  }
  if (chargerPowers.value.includes(value)) {
    fieldErrors.value = { ...fieldErrors.value, charger_powers_kw: '该功率档位已存在' };
    return;
  }
  if (chargerPowers.value.length >= MAX_POWER_TIERS) {
    fieldErrors.value = {
      ...fieldErrors.value,
      charger_powers_kw: `最多选择 ${MAX_POWER_TIERS} 种不同功率档位`,
    };
    return;
  }
  chargerPowers.value = [...chargerPowers.value, value].sort((a, b) => b - a);
  customPower.value = undefined;
  fieldErrors.value = { ...fieldErrors.value, charger_powers_kw: '' };
}

function validate(): boolean {
  const errors: Record<string, string> = {};
  const scene = activeScenario.value;
  const capacity = Number(transformerCapacity.value);
  if (!Number.isFinite(capacity) || capacity <= 0) {
    errors.transformer_capacity_kva = '请输入大于 0 的变压器容量';
  } else if (
    scene &&
    (capacity < scene.min_transformer_kva || capacity > scene.max_transformer_kva)
  ) {
    errors.transformer_capacity_kva = `允许范围为 ${scene.min_transformer_kva} ~ ${scene.max_transformer_kva} kVA`;
  }
  if (transformerType.value === 'shared') {
    const load = Number(fixedLoad.value);
    if (!Number.isFinite(load) || load <= 0) {
      errors.fixed_load_kw = '非独立变压器必须填写大于 0 的固定负荷';
    }
  }
  const rawSpaces = parkingSpaceCount.value as number | null | undefined;
  if (
    rawSpaces === null ||
    rawSpaces === undefined ||
    !Number.isInteger(rawSpaces) ||
    rawSpaces <= 0
  ) {
    errors.parking_space_count = '请输入大于 0 的整数车位数量';
  } else if (rawSpaces > 100000) {
    errors.parking_space_count = '车位数量不能超过 100000 个';
  }
  if (chargerPowers.value.length === 0) {
    errors.charger_powers_kw = '至少选择 1 种充电桩功率档位';
  } else if (chargerPowers.value.length > MAX_POWER_TIERS) {
    errors.charger_powers_kw = `最多支持 ${MAX_POWER_TIERS} 种不同功率档位`;
  } else if (new Set(chargerPowers.value).size !== chargerPowers.value.length) {
    errors.charger_powers_kw = '功率档位不能重复';
  }
  if (advancedOpen.value) {
    if (overrides.simultaneity_factor <= 0 || overrides.simultaneity_factor > 1) {
      errors.simultaneity_factor = '同时系数需大于 0 且不超过 1';
    }
    if (overrides.power_factor < 0.7 || overrides.power_factor > 1) {
      errors.power_factor = '功率因数需在 0.7 ~ 1 之间';
    }
    if (overrides.load_rate <= 0 || overrides.load_rate > 1) {
      errors.load_rate = '负荷率上限需大于 0 且不超过 1';
    }
    if (overrides.charger_efficiency < 0.7 || overrides.charger_efficiency > 1) {
      errors.charger_efficiency = '充电桩效率需在 0.7 ~ 1 之间';
    }
  }
  fieldErrors.value = errors;
  return Object.keys(errors).length === 0;
}

async function runCalculation() {
  if (!activeScenario.value || !validate()) return;
  requestController?.abort();
  const controller = new AbortController();
  requestController = controller;
  calculating.value = true;
  error.value = null;
  try {
    const data = await calculateCapacity(
      {
        scene_code: selectedCode.value,
        transformer_capacity_kva: Number(transformerCapacity.value),
        transformer_type: transformerType.value,
        fixed_load_kw: transformerType.value === 'shared' ? Number(fixedLoad.value) : 0,
        parking_space_count: Number(parkingSpaceCount.value),
        charger_powers_kw: [...chargerPowers.value],
        simultaneity_factor: overrides.simultaneity_factor,
        power_factor: overrides.power_factor,
        load_rate: overrides.load_rate,
        charger_efficiency: overrides.charger_efficiency,
      },
      controller.signal,
    );
    result.value = data;
    const preferredIndex = data.schemes.findIndex((item) => item.recommended);
    activeSchemeIndex.value = preferredIndex >= 0 ? preferredIndex : 0;
  } catch (reason) {
    if (reason instanceof DOMException && reason.name === 'AbortError') return;
    error.value =
      reason instanceof ApiError
        ? reason.message
        : reason instanceof Error
          ? reason.message
          : '容量测算失败，请稍后重试';
  } finally {
    if (!controller.signal.aborted) calculating.value = false;
  }
}

function formatNumber(value: number | string | undefined | null, digits = 2): string {
  const amount = Number(value ?? 0);
  if (!Number.isFinite(amount)) return '0';
  return amount.toLocaleString('zh-CN', {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });
}

function formatPower(value: number | string): string {
  const amount = Number(value);
  if (!Number.isFinite(amount)) return String(value);
  return amount.toLocaleString('zh-CN', { maximumFractionDigits: 2 });
}

function tierSummary(scheme: CapacityScheme): string {
  return scheme.tiers
    .map((tier) => `${formatPower(tier.charger_power_kw)}kW×${tier.count}`)
    .join(' + ');
}

function formatSpaces(value: number | null | undefined): string {
  return value === null || value === undefined ? '未限制' : `${value} 个`;
}

onMounted(async () => {
  const controller = new AbortController();
  requestController = controller;
  try {
    scenarios.value = await listCapacityScenarios(controller.signal);
    if (scenarios.value.length > 0) {
      const preferred =
        scenarios.value.find((item) => item.code === 'residential') ?? scenarios.value[0];
      selectedCode.value = preferred.code;
      chargerPowers.value = defaultPowersForScene(preferred);
      resetOverrides();
    }
  } catch (reason) {
    if (reason instanceof DOMException && reason.name === 'AbortError') return;
    error.value = reason instanceof Error ? reason.message : '场景配置加载失败';
  } finally {
    if (!controller.signal.aborted) loadingScenarios.value = false;
  }
  if (scenarios.value.length > 0) {
    await runCalculation();
  }
});

onBeforeUnmount(() => requestController?.abort());
</script>

<template>
  <div class="capacity-page">
    <header class="capacity-header">
      <div class="capacity-header__inner">
        <a class="brand" href="/" aria-label="奥能电源首页" @click.prevent="emit('back')">
          <span class="brand__mark"><ThunderboltFilled /></span>
          <span><strong>奥能电源</strong><small>SMART CHARGING</small></span>
        </a>
        <div class="capacity-header__actions">
          <span class="capacity-header__tag"><SafetyCertificateOutlined /> 容量测算工具</span>
          <ThemeToggle />
          <Button type="text" @click="emit('back')"><ArrowLeftOutlined /> 返回产品首页</Button>
        </div>
      </div>
    </header>

    <main class="capacity-main">
      <section class="capacity-hero">
        <span class="hero-eyebrow"><ThunderboltOutlined /> CAPACITY PLANNER</span>
        <h1>充电桩<em>容量测算</em></h1>
        <p>
          输入场景类型、变压器容量、车位数量与至多 3 种功率档位，自动测算可安装台数，并给出多种多档位配置方案与可追溯的完整计算过程。
        </p>
        <div class="capacity-hero__chips">
          <span>4 类场景参数</span>
          <span>最多 3 种功率档位</span>
          <span>车位数量约束</span>
          <span>多方案比选</span>
          <span>计算过程可溯源</span>
        </div>
      </section>

      <div class="capacity-layout">
        <section class="capacity-panel capacity-input-panel">
          <div class="capacity-panel__heading">
            <span class="step-index">01</span>
            <div>
              <h2>输入测算条件</h2>
              <p>场景参数默认读取配置表，可在高级参数中临时调整。</p>
            </div>
          </div>

          <Spin :spinning="loadingScenarios">
            <div class="capacity-field">
              <label>应用场景</label>
              <div class="scene-grid">
                <button
                  v-for="scene in scenarios"
                  :key="scene.code"
                  type="button"
                  class="scene-card"
                  :class="{ 'is-active': scene.code === selectedCode }"
                  @click="selectScenario(scene)"
                >
                  <strong>{{ scene.name }}</strong>
                  <span>{{ scene.description }}</span>
                  <em>
                    Kx {{ scene.simultaneity_factor }} · cosφ {{ scene.power_factor }} · β
                    {{ scene.load_rate }}
                  </em>
                </button>
              </div>
            </div>

            <div class="capacity-field">
              <label>变压器类型</label>
              <div class="transformer-toggle">
                <button
                  type="button"
                  :class="{ 'is-active': transformerType === 'dedicated' }"
                  @click="transformerType = 'dedicated'"
                >
                  <strong>独立变压器</strong>
                  <span>充电桩专用，无需扣除固定负荷</span>
                </button>
                <button
                  type="button"
                  :class="{ 'is-active': transformerType === 'shared' }"
                  @click="transformerType = 'shared'"
                >
                  <strong>非独立变压器</strong>
                  <span>共用变压器，需先扣除固定负荷</span>
                </button>
              </div>
            </div>

            <div class="capacity-input-grid">
              <div class="capacity-field" :class="{ 'has-error': fieldErrors.transformer_capacity_kva }">
                <label>变压器容量 <em>kVA</em></label>
                <InputNumber
                  v-model:value="transformerCapacity"
                  class="capacity-number-input"
                  :min="0"
                  :max="activeScenario?.max_transformer_kva ?? 100000"
                  :step="10"
                  :controls="false"
                  placeholder="例如 630"
                />
                <small v-if="activeScenario">
                  范围 {{ activeScenario.min_transformer_kva }} ~
                  {{ activeScenario.max_transformer_kva }} kVA
                </small>
                <span v-if="fieldErrors.transformer_capacity_kva" class="field-error">
                  {{ fieldErrors.transformer_capacity_kva }}
                </span>
              </div>

              <div
                v-if="transformerType === 'shared'"
                class="capacity-field"
                :class="{ 'has-error': fieldErrors.fixed_load_kw }"
              >
                <label>固定负荷 <em>kW</em></label>
                <InputNumber
                  v-model:value="fixedLoad"
                  class="capacity-number-input"
                  :min="0"
                  :step="10"
                  :controls="false"
                  placeholder="例如 300"
                />
                <small>固定负荷按 cosφ_fixed 折算为视在容量后扣除</small>
                <span v-if="fieldErrors.fixed_load_kw" class="field-error">
                  {{ fieldErrors.fixed_load_kw }}
                </span>
              </div>
              <div v-else class="capacity-field capacity-field--note">
                <label>固定负荷 <em>kW</em></label>
                <div class="fixed-load-note">
                  <CheckCircleOutlined /> 独立变压器当前固定负荷按 0 kW 计
                </div>
              </div>

              <div class="capacity-field" :class="{ 'has-error': fieldErrors.parking_space_count }">
                <label>车位数量 <em>个</em></label>
                <InputNumber
                  v-model:value="parkingSpaceCount"
                  class="capacity-number-input"
                  :min="1"
                  :max="100000"
                  :step="1"
                  :precision="0"
                  :controls="false"
                  placeholder="例如 100"
                />
                <small>按 1 台充电桩占用 1 个车位计，方案总台数不超过可用车位</small>
                <span v-if="fieldErrors.parking_space_count" class="field-error">
                  {{ fieldErrors.parking_space_count }}
                </span>
              </div>
            </div>

            <div class="capacity-field" :class="{ 'has-error': fieldErrors.charger_powers_kw }">
              <label>
                充电桩功率档位 <em>最多 {{ MAX_POWER_TIERS }} 种，可同时选择多种</em>
              </label>
              <div class="selected-powers">
                <span v-for="power in chargerPowers" :key="power" class="power-tag">
                  {{ formatPower(power) }} kW
                  <button type="button" aria-label="移除功率档位" @click="removePower(power)">
                    ×
                  </button>
                </span>
                <span v-if="chargerPowers.length === 0" class="selected-powers__empty">
                  尚未选择功率档位
                </span>
                <span class="selected-powers__count">{{ chargerPowers.length }}/{{ MAX_POWER_TIERS }}</span>
              </div>
              <span class="preset-label">常用功率档位（点击增减）</span>
              <div class="power-presets">
                <button
                  v-for="power in POWER_PRESETS"
                  :key="power"
                  type="button"
                  :class="{ 'is-active': chargerPowers.includes(power) }"
                  :disabled="chargerPowers.length >= MAX_POWER_TIERS && !chargerPowers.includes(power)"
                  @click="togglePresetPower(power)"
                >
                  {{ power }} kW
                </button>
              </div>
              <div class="custom-power-row">
                <InputNumber
                  v-model:value="customPower"
                  class="capacity-number-input"
                  :min="0"
                  :max="5000"
                  :step="1"
                  :controls="false"
                  placeholder="自定义单桩功率（kW）"
                  @press-enter="addCustomPower"
                />
                <Button
                  class="custom-power-button"
                  :disabled="chargerPowers.length >= MAX_POWER_TIERS"
                  @click="addCustomPower"
                >
                  + 添加档位
                </Button>
              </div>
              <small>
                同一场景可同时配置 1~3 种不同功率档位，系统会自动给出多种多档位配置方案供比选。
              </small>
              <span v-if="fieldErrors.charger_powers_kw" class="field-error">
                {{ fieldErrors.charger_powers_kw }}
              </span>
            </div>

            <div class="advanced-panel">
              <button type="button" class="advanced-toggle" @click="advancedOpen = !advancedOpen">
                <span>{{ advancedOpen ? '收起高级参数' : '调整本次高级参数' }}</span>
                <ArrowRightOutlined :class="{ 'is-open': advancedOpen }" />
              </button>
              <div v-if="advancedOpen" class="advanced-body">
                <div class="advanced-grid">
                  <div class="capacity-field" :class="{ 'has-error': fieldErrors.simultaneity_factor }">
                    <label>同时系数 Kx</label>
                    <InputNumber
                      v-model:value="overrides.simultaneity_factor"
                      class="capacity-number-input"
                      :min="0.01"
                      :max="1"
                      :step="0.05"
                      :controls="false"
                    />
                    <span v-if="fieldErrors.simultaneity_factor" class="field-error">
                      {{ fieldErrors.simultaneity_factor }}
                    </span>
                  </div>
                  <div class="capacity-field" :class="{ 'has-error': fieldErrors.power_factor }">
                    <label>功率因数 cosφ</label>
                    <InputNumber
                      v-model:value="overrides.power_factor"
                      class="capacity-number-input"
                      :min="0.7"
                      :max="1"
                      :step="0.01"
                      :controls="false"
                    />
                    <span v-if="fieldErrors.power_factor" class="field-error">
                      {{ fieldErrors.power_factor }}
                    </span>
                  </div>
                  <div class="capacity-field" :class="{ 'has-error': fieldErrors.load_rate }">
                    <label>负荷率上限 β</label>
                    <InputNumber
                      v-model:value="overrides.load_rate"
                      class="capacity-number-input"
                      :min="0.01"
                      :max="1"
                      :step="0.05"
                      :controls="false"
                    />
                    <span v-if="fieldErrors.load_rate" class="field-error">
                      {{ fieldErrors.load_rate }}
                    </span>
                  </div>
                  <div class="capacity-field" :class="{ 'has-error': fieldErrors.charger_efficiency }">
                    <label>充电桩效率 η</label>
                    <InputNumber
                      v-model:value="overrides.charger_efficiency"
                      class="capacity-number-input"
                      :min="0.7"
                      :max="1"
                      :step="0.01"
                      :controls="false"
                    />
                    <span v-if="fieldErrors.charger_efficiency" class="field-error">
                      {{ fieldErrors.charger_efficiency }}
                    </span>
                  </div>
                </div>
                <Button size="small" type="text" @click="resetOverrides">恢复场景默认参数</Button>
              </div>
            </div>

            <Alert
              v-if="error"
              class="capacity-alert"
              type="error"
              show-icon
              message="测算失败"
              :description="error"
            />

            <Button
              type="primary"
              size="large"
              block
              class="calculate-button"
              :loading="calculating"
              :disabled="loadingScenarios || !activeScenario"
              @click="runCalculation"
            >
              <ThunderboltOutlined /> 开始测算
            </Button>
          </Spin>
        </section>

        <section class="capacity-panel capacity-result-panel">
          <div class="capacity-panel__heading">
            <span class="step-index">02</span>
            <div>
              <h2>测算结果与多方案比选</h2>
              <p>展示多档位配置方案、可安装台数、容量利用率及容量校核。</p>
            </div>
          </div>

          <div v-if="calculating && !result" class="result-loading">
            <Spin size="large" />
            <span>正在测算...</span>
          </div>

          <template v-else-if="result">
            <div class="result-params base-params">
              <span>变压器可用容量 <strong>{{ formatNumber(result.base_capacity.usable_capacity_kva) }} kVA</strong></span>
              <span>固定负荷占用 <strong>{{ formatNumber(result.base_capacity.fixed_load_capacity_kva) }} kVA</strong></span>
              <span>充电桩可用容量 <strong>{{ formatNumber(result.base_capacity.available_capacity_kva) }} kVA</strong></span>
              <span>车位数量 <strong>{{ formatSpaces(result.inputs.parking_space_count) }}</strong></span>
              <span>同时系数 Kx <strong>{{ result.parameters.simultaneity_factor }}</strong></span>
              <span>功率因数 cosφ <strong>{{ result.parameters.power_factor }}</strong></span>
              <span>负荷率上限 β <strong>{{ result.parameters.load_rate }}</strong></span>
              <span>充电桩效率 η <strong>{{ result.parameters.charger_efficiency }}</strong></span>
            </div>

            <Alert
              v-for="(warning, index) in result.warnings"
              :key="index"
              class="capacity-warning"
              type="warning"
              show-icon
              :message="warning"
            />

            <template v-if="result.schemes.length > 0">
              <div class="scheme-list">
                <button
                  v-for="(scheme, index) in result.schemes"
                  :key="scheme.strategy_code"
                  type="button"
                  class="scheme-card"
                  :class="{ 'is-active': index === activeSchemeIndex }"
                  @click="activeSchemeIndex = index"
                >
                  <div class="scheme-card__head">
                    <strong>{{ scheme.strategy_name }}</strong>
                    <div class="scheme-card__badges">
                      <span v-if="scheme.recommended" class="scheme-recommended">推荐</span>
                      <span v-if="scheme.parking_limited" class="scheme-parking-badge">车位受限</span>
                    </div>
                  </div>
                  <div class="scheme-card__count">
                    {{ scheme.installable_count }}<small>台</small>
                  </div>
                  <div class="scheme-card__mix">{{ tierSummary(scheme) }}</div>
                  <div class="scheme-card__stats">
                    <span>装机 {{ formatNumber(scheme.installed_power_kw, 0) }} kW</span>
                    <span>利用率 {{ formatNumber(scheme.capacity_utilization_percent) }}%</span>
                    <span v-if="scheme.parking_space_count !== null">
                      车位 {{ scheme.occupied_spaces }}/{{ scheme.parking_space_count }}
                    </span>
                  </div>
                </button>
              </div>

              <template v-if="activeScheme">
                <div class="result-hero">
                  <div>
                    <span class="result-caption">
                      {{ activeScheme.strategy_name }} · 建议可安装充电桩
                    </span>
                    <div class="result-count">
                      {{ activeScheme.installable_count }}<small>台</small>
                    </div>
                    <p>
                      {{ result.scene.name }} ·
                      {{
                        result.inputs.transformer_type === 'dedicated'
                          ? '独立变压器'
                          : '非独立变压器'
                      }}
                      · 变压器 {{ formatNumber(result.inputs.transformer_capacity_kva, 0) }} kVA ·
                      功率档位
                      {{ result.inputs.charger_powers_kw.map(formatPower).join(' / ') }} kW ·
                      车位 {{ formatSpaces(result.inputs.parking_space_count) }}
                    </p>
                  </div>
                  <div class="result-badge">
                    <span>可用容量利用率</span>
                    <strong>{{ formatNumber(activeScheme.capacity_utilization_percent) }}%</strong>
                    <small>
                      投运后变压器负载率
                      {{ formatNumber(activeScheme.transformer_load_rate_percent) }}%
                    </small>
                  </div>
                </div>

                <p class="scheme-description">{{ activeScheme.description }}</p>

                <Alert
                  v-if="activeScheme.parking_limited"
                  class="capacity-warning"
                  type="info"
                  show-icon
                  :message="`车位数量约束生效：按容量本可安装更多充电桩，但受 ${activeScheme.parking_space_count} 个车位限制，本方案总台数已缩减至 ${activeScheme.installable_count} 台（占用 ${activeScheme.occupied_spaces} 个，剩余 ${activeScheme.remaining_spaces} 个）。`"
                />

                <div class="tier-breakdown">
                  <div class="tier-breakdown__head">
                    <span>功率档位</span>
                    <span>配置数量</span>
                    <span>单台等效需求</span>
                    <span>小计需求容量</span>
                  </div>
                  <div
                    v-for="tier in activeScheme.tiers"
                    :key="tier.charger_power_kw"
                    class="tier-row"
                  >
                    <strong>{{ formatPower(tier.charger_power_kw) }} kW</strong>
                    <span>{{ tier.count }} 台</span>
                    <span>{{ formatNumber(tier.unit_required_capacity_kva, 4) }} kVA</span>
                    <span>{{ formatNumber(tier.demand_capacity_kva) }} kVA</span>
                  </div>
                </div>

                <div class="result-metrics result-metrics--compact">
                  <div class="metric-card">
                    <span>投运后充电负荷</span>
                    <strong>{{ formatNumber(activeScheme.total_charger_demand_kva) }} <small>kVA</small></strong>
                  </div>
                  <div class="metric-card">
                    <span>剩余容量</span>
                    <strong>{{ formatNumber(activeScheme.remaining_capacity_kva) }} <small>kVA</small></strong>
                  </div>
                  <div class="metric-card">
                    <span>装机功率</span>
                    <strong>{{ formatNumber(activeScheme.installed_power_kw) }} <small>kW</small></strong>
                  </div>
                  <div class="metric-card">
                    <span>投运后变压器负载率</span>
                    <strong>{{ formatNumber(activeScheme.transformer_load_rate_percent) }} <small>%</small></strong>
                  </div>
                  <div class="metric-card">
                    <span>车位占用（占用 / 总数 · 剩余）</span>
                    <strong v-if="activeScheme.parking_space_count !== null">
                      {{ activeScheme.occupied_spaces }} <small>/ {{ activeScheme.parking_space_count }} 个 · 剩余
                        {{ activeScheme.remaining_spaces }}</small>
                    </strong>
                    <strong v-else>未限制 <small>个</small></strong>
                  </div>
                </div>

                <div class="result-actions">
                  <Button class="trace-button" @click="traceDrawerOpen = true">
                    查看计算过程（{{ activeScheme.steps.length }} 步） <ArrowRightOutlined />
                  </Button>
                  <small>包含多档位公式、分配过程、容量校核与计算假设</small>
                </div>
              </template>
            </template>

            <div v-else class="result-empty result-empty--warning">
              <ThunderboltOutlined />
              <p>当前参数下没有可行的配置方案</p>
              <span>请调整变压器容量、固定负荷或功率档位后重新测算</span>
            </div>
          </template>

          <div v-else class="result-empty">
            <ThunderboltOutlined />
            <p>填写左侧参数后点击“开始测算”查看结果</p>
          </div>
        </section>
      </div>
    </main>

    <Drawer
      v-model:open="traceDrawerOpen"
      placement="right"
      :width="720"
      class="trace-drawer"
    >
      <template #title>
        <span class="trace-drawer__title">
          <ThunderboltOutlined /> 计算过程溯源
          <template v-if="activeScheme"> · {{ activeScheme.strategy_name }}</template>
        </span>
      </template>
      <template #extra>
        <span class="trace-drawer__count">共 {{ activeScheme?.steps.length ?? 0 }} 步</span>
      </template>

      <div v-if="result && activeScheme" class="trace-drawer__body">
        <div class="trace-drawer__summary">
          <div>
            <strong>
              {{ result.scene.name }} · {{ formatNumber(result.inputs.transformer_capacity_kva, 0) }} kVA ·
              功率档位 {{ result.inputs.charger_powers_kw.map(formatPower).join(' / ') }} kW
            </strong>
            <span>
              {{
                result.inputs.transformer_type === 'dedicated'
                  ? '独立变压器'
                  : `非独立变压器 · 固定负荷 ${formatNumber(result.inputs.fixed_load_kw, 0)} kW`
              }}
              · 车位 {{ formatSpaces(result.inputs.parking_space_count) }}
              <template v-if="activeScheme.parking_space_count !== null">
                · 占用 {{ activeScheme.occupied_spaces }} 个 · 剩余 {{ activeScheme.remaining_spaces }} 个
              </template>
            </span>
            <span class="trace-drawer__mix">{{ tierSummary(activeScheme) }}</span>
          </div>
          <div class="trace-drawer__result">
            <span>可安装</span>
            <strong>{{ activeScheme.installable_count }} 台</strong>
          </div>
        </div>

        <div class="result-params">
          <span>同时系数 Kx <strong>{{ result.parameters.simultaneity_factor }}</strong></span>
          <span>功率因数 cosφ <strong>{{ result.parameters.power_factor }}</strong></span>
          <span>负荷率上限 β <strong>{{ result.parameters.load_rate }}</strong></span>
          <span>充电桩效率 η <strong>{{ result.parameters.charger_efficiency }}</strong></span>
          <span>车位数量 <strong>{{ formatSpaces(result.inputs.parking_space_count) }}</strong></span>
        </div>

        <ol class="calc-steps">
          <li v-for="step in activeScheme.steps" :key="step.order" class="calc-step">
            <span class="calc-step__index">{{ step.order }}</span>
            <div class="calc-step__body">
              <h4>{{ step.title }}</h4>
              <code>{{ step.formula }}</code>
              <p class="calc-step__substitution">{{ step.substitution }}</p>
              <p class="calc-step__result">
                结果：{{ step.result }}<template v-if="step.unit"> {{ step.unit }}</template>
              </p>
              <p class="calc-step__desc">{{ step.description }}</p>
            </div>
          </li>
        </ol>

        <div class="assumptions">
          <h3>计算假设与说明</h3>
          <ul>
            <li v-for="(item, index) in result.assumptions" :key="index">{{ item }}</li>
          </ul>
        </div>
      </div>
    </Drawer>
  </div>
</template>
