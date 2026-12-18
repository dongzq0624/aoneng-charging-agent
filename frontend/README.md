# frontend

Vue 3 + Ant Design Vue + Vite 充电桩产品商城与智能充电助手前端。

## 本地运行

```powershell
pnpm install
pnpm dev
```

访问：

```text
http://localhost:5173
```

## 后端地址配置

本地开发默认代理到 `http://127.0.0.1:8001`。如需覆盖，复制 `.env.example` 为 `.env.local` 后修改 `VITE_BACKEND_HOST` 和 `VITE_BACKEND_PORT`。

容器运行时通过 `BACKEND_HOST` 和 `BACKEND_PORT` 配置 Nginx 代理目标，默认值为 `backend:8001`。

## 页面说明

- `/`：充电桩产品列表与分类筛选
- `/advisor`：智能充电助手，支持选型推荐、找站查电价、故障报修与工单进度查询
