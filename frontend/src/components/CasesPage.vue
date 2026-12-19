<script setup lang="ts">
import { computed, ref } from 'vue';
import { Modal } from 'ant-design-vue';
import { AppstoreOutlined } from '@ant-design/icons-vue';

import { CASE_CATEGORIES } from '../casesData';
import type { CaseProject } from '../casesData';

const activeCase = ref(0);
const activeProject = ref<CaseProject | null>(null);
const activeCategory = computed(() => CASE_CATEGORIES[activeCase.value]);
</script>

<template>
  <div class="capacity-tab">
    <div class="capacity-main">
      <section class="capacity-hero">
        <span class="hero-eyebrow"><AppstoreOutlined /> PROJECT CASES</span>
        <h1>项目<em>案例</em></h1>
        <p>
          覆盖公交枢纽、高速服务区、重卡物流、光储充一体化与海外市场等应用场景，以下为奥能电源部分项目案例，点击卡片可查看大图。
        </p>
        <div class="capacity-hero__chips">
          <span v-for="category in CASE_CATEGORIES" :key="category.key">
            {{ category.label }} · {{ category.projects.length }}
          </span>
        </div>
      </section>

      <section class="cases-board">
        <div class="case-tabs" role="tablist" aria-label="项目案例分类">
          <button
            v-for="(category, index) in CASE_CATEGORIES"
            :key="category.key"
            class="standard-chip"
            :class="{ 'is-active': index === activeCase }"
            type="button"
            role="tab"
            :aria-selected="index === activeCase"
            @click="activeCase = index"
          >
            {{ category.label }}
            <em class="case-tabs__count">{{ category.projects.length }}</em>
          </button>
        </div>

        <div class="case-grid">
          <article
            v-for="project in activeCategory.projects"
            :key="project.title"
            class="case-card"
            :class="project.layout ? `case-card--${project.layout}` : ''"
          >
            <button
              class="case-card__button"
              type="button"
              :aria-label="`查看${project.title}大图`"
              @click="activeProject = project"
            >
              <span class="case-card__media">
                <img :src="project.image" :alt="`${project.location} · ${project.title}`" loading="lazy" />
              </span>
              <span class="case-card__title">{{ project.title }}</span>
            </button>
          </article>
        </div>
      </section>
    </div>

    <Modal
      :open="activeProject !== null"
      :title="activeProject ? `${activeProject.location} · ${activeProject.title}` : ''"
      :footer="null"
      :width="1000"
      @cancel="activeProject = null"
    >
      <img
        v-if="activeProject"
        class="case-preview__image"
        :src="activeProject.image"
        :alt="activeProject.title"
      />
    </Modal>
  </div>
</template>
