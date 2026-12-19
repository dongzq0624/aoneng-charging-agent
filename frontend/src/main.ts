import { computed, createApp, defineComponent, h } from 'vue';
import Antd, { ConfigProvider, theme } from 'ant-design-vue';
import 'ant-design-vue/dist/reset.css';
import App from './App.vue';
import { initTheme, useTheme } from './theme';
import './styles.css';

const DARK_TOKENS = {
  colorPrimary: '#0047BB',
  colorInfo: '#3B7BFF',
  colorSuccess: '#5cf2a8',
  colorWarning: '#ffc15e',
  colorError: '#ff6b85',
  colorBgBase: '#050b14',
  colorBgContainer: '#0a1627',
  colorBgElevated: '#0e1d33',
  colorBorder: 'rgba(125, 173, 252, 0.18)',
  colorBorderSecondary: 'rgba(125, 173, 252, 0.12)',
  colorText: '#e9f5ff',
  colorTextSecondary: '#b6cbe0',
  colorTextTertiary: '#8098b3',
  borderRadius: 12,
  controlHeight: 40,
  fontFamily: 'Inter, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif',
};

const LIGHT_TOKENS = {
  colorPrimary: '#0047BB',
  colorInfo: '#1A5FE0',
  colorSuccess: '#16a34a',
  colorWarning: '#d97706',
  colorError: '#dc2626',
  colorBgBase: '#f4f8fd',
  colorBgContainer: '#ffffff',
  colorBgElevated: '#ffffff',
  colorBorder: 'rgba(15, 58, 95, 0.16)',
  colorBorderSecondary: 'rgba(15, 58, 95, 0.1)',
  colorText: '#10243a',
  colorTextSecondary: '#3c536b',
  colorTextTertiary: '#647b93',
  borderRadius: 12,
  controlHeight: 40,
  fontFamily: 'Inter, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif',
};

initTheme();

const Root = defineComponent({
  name: 'Root',
  setup() {
    const { themeMode } = useTheme();
    const themeConfig = computed(() => ({
      algorithm: themeMode.value === 'dark' ? theme.darkAlgorithm : theme.defaultAlgorithm,
      token: themeMode.value === 'dark' ? DARK_TOKENS : LIGHT_TOKENS,
    }));
    return () => h(ConfigProvider, { theme: themeConfig.value }, { default: () => h(App) });
  },
});

createApp(Root).use(Antd).mount('#root');
