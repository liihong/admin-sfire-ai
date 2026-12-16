# admin-sfire-ai

火源相关工程放在同一个仓库里。各端独立开发，接口都走 `backend`。

## 目录

### `backend`

FastAPI 后端。管理端接口在 `/api/v1/admin`，C 端（小程序和 Web）在 `/api/v1/client`，另有 v2 技能组装接口。用户、智能体、算力、支付、顶妈等业务都在这里。

### `admin-frontend`

B 端管理后台（Vue 3、Vite、TypeScript、Element Plus / Geeker-Admin）。原先在 `frontend`，被工作台替换后单独恢复到本目录。页面包括数据大屏、用户/角色、智能体、算力财务、顶妈知识库、技能组装等，接口走 `/api/v1/admin`。

```bash
cd admin-frontend
pnpm install
pnpm dev
```

### `frontend`

Web 工作台，由原来的 `sf-workbench` 整目录迁入。技术栈是 Vue 3、Vite、TypeScript、Element Plus。包含登录、IP 控制台、灵感、资产和定价。

```bash
cd frontend
pnpm install
pnpm dev
```

生产构建是 `pnpm build`。开发时把 `VITE_API_BASE_URL` 留空，请求走当前站点的 `/api`，由 Vite 按 `VITE_DEV_PROXY_TARGET` 转发到后端（默认 `http://127.0.0.1:8000`）。

### `miniprogram`

火源文案微信小程序，uni-app + Vue 3。页面包括发现、IP 操作台和我的。

```bash
cd miniprogram
npm run dev:mp-weixin
```

### `deploy`

线上部署配置：Nginx、systemd 服务，以及首次部署和日常更新脚本。日常更新：

```bash
sudo bash deploy/deploy.sh [backend|frontend|admin|all]
```

- `admin`：构建 `admin-frontend`，部署到 `https://sourcefire.cn/sfire-admin/#/login`
- `frontend`：构建 `frontend` 工作台，部署到 `https://ai.sourcefire.cn/`
- `all`：后端 + 管理后台 + C 端工作台

### `docs`

跨子项目的方案文档。目前主要是顶妈知识库方案（`docs/plans`、`docs/dingma`）。顶妈小程序本体已迁到 [liihong/dingma](https://github.com/liihong/dingma)。本仓库仍保留顶妈后端接口：C 端 `/api/v1/client/dingma`，管理端 `/api/v1/admin/dingma`。

## 根目录其他文件

- `index.html`：产品落地页（火源编导运营智能体），不属于 `frontend` 工程。
- `.cursorrules`：本仓库的后端接口和联调约定。
