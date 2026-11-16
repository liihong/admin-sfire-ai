# SourceFire AI 工作台 (sf-workbench)

> 星星之火，可以燎原 —— 数据驱动的爆款工厂

火源 AI 引擎全力驱动，助您生成爆款内容。底层全面接入 Claude 模型，支持多 IP 矩阵并发操盘，让细微灵感瞬间引爆全网声量。

## 项目结构

```
sf/
├── sf-web/        # Web 工作台（主应用）
├── sf-website/    # 官网落地页
├── sf-minigrom/   # 微信小程序（UniApp）
└── README.md
```

## 子项目说明

### sf-web

主工作台应用，提供 IP 管理、AI 对话、文案精炼、算力管理等功能。

- **技术栈**：Vue 3 + Vite + TypeScript + Element Plus
- **开发**：`npm run dev`
- **构建**：`npm run build`

```bash
cd sf-web
npm install
npm run dev
```

### sf-website

品牌官网与落地页，展示产品能力与定价信息。

- **技术栈**：Vue 3 + Vite + TypeScript + Tailwind CSS
- **开发**：`npm run dev`
- **构建**：`npm run build`

```bash
cd sf-website
npm install
npm run dev
```

### sf-minigrom

SourceFire AI 微信小程序端。

- **技术栈**：UniApp + Vue 3 + TypeScript
- **H5 开发**：`npm run dev:h5`
- **微信小程序开发**：`npm run dev:mp-weixin`

```bash
cd sf-minigrom
npm install
npm run dev:h5
```

## 环境要求

- Node.js >= 18
- npm / pnpm

## 快速开始

```bash
# 克隆仓库
git clone git@github.com:littlegrass003-cwz/sf-workbench.git
cd sf-workbench

# 安装并启动 Web 工作台
cd sf-web && npm install && npm run dev
```

## License

Private
