# 火源 Web 工作台

Vue 3 + Vite + TypeScript + Element Plus。提供登录、IP 控制台、灵感、资产和定价。

界面规范只维护仓库根目录的 `docs/design/sourcefire-design-system.md`。新增或修改页面 UI 时先读该文件，尤其是第 17 节。

## 开发

```bash
pnpm install
pnpm dev
```

构建：`pnpm build`。预览构建结果：`pnpm preview`。

需要 Node.js 18 及以上。

## 环境变量

开发环境见 `.env.development`：

- `VITE_API_BASE_URL` 留空时，请求走当前站点的 `/api`
- `VITE_DEV_PROXY_TARGET` 是 Vite 把 `/api` 转发到的后端地址，默认 `http://127.0.0.1:8000`

生产环境见 `.env.production`。`VITE_API_BASE_URL` 留空时同样请求同源 `/api`，需要由 Nginx 把 `/api` 代理到后端。线上地址是 `https://ai.sourcefire.cn/`。
