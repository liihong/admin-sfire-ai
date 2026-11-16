# admin-sfire-ai

火源相关工程放在同一个仓库里。各端独立开发，接口都走 `backend`。

## 目录

### `backend`

FastAPI 后端。管理端接口在 `/api/v1/admin`，C 端（小程序和 Web）在 `/api/v1/client`，另有 v2 技能组装接口。用户、智能体、算力、支付、顶妈等业务都在这里。

### `frontend`

Web 工作台，由原来的 `sf-workbench` 整目录迁入，并替换掉旧的管理后台。技术栈是 Vue 3、Vite、TypeScript、Element Plus。包含登录、IP 控制台、灵感、资产和定价。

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

### `dingma`

顶妈 AI 营销大师小程序，同样是 uni-app，和火源主小程序分开维护。

```bash
cd dingma
npm run dev:mp-weixin
```

### `deploy`

线上部署配置：Nginx、systemd 服务，以及首次部署和日常更新脚本。日常更新：

```bash
sudo bash deploy/deploy.sh [backend|frontend|all]
```

前端部署脚本使用当前工作台的 `pnpm build`。

### `docs`

跨子项目的方案文档。目前主要是顶妈知识库方案（`docs/plans`、`docs/dingma`）。某个端自己的说明仍放在该目录的 `README` 或 `docs` 里。

## 根目录其他文件

- `index.html`：产品落地页（火源编导运营智能体），不属于 `frontend` 工程。
- `.cursorrules`：本仓库的后端接口和联调约定。
