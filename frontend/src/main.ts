import { createApp, h } from 'vue';
import Antd, { ConfigProvider, theme } from 'ant-design-vue';
import 'ant-design-vue/dist/reset.css';
import App from './App.vue';
import './styles.css';

const app = createApp({
  render: () =>
    h(
      ConfigProvider,
      {
        theme: {
          algorithm: theme.darkAlgorithm,
          token: {
            colorPrimary: '#2ee6c5',
            colorInfo: '#22d3ee',
            colorSuccess: '#5cf2a8',
            colorWarning: '#ffc15e',
            colorError: '#ff6b85',
            colorBgBase: '#050b14',
            colorBgContainer: '#0a1627',
            colorBgElevated: '#0e1d33',
            colorBorder: 'rgba(125, 211, 252, 0.18)',
            colorBorderSecondary: 'rgba(125, 211, 252, 0.12)',
            colorText: '#e9f5ff',
            colorTextSecondary: '#b6cbe0',
            colorTextTertiary: '#8098b3',
            borderRadius: 12,
            controlHeight: 40,
            fontFamily: 'Inter, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif',
          },
        },
      },
      { default: () => h(App) },
    ),
});

app.use(Antd);
app.mount('#root');
