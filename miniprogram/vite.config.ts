import { defineConfig } from "vite";
import uni from "@dcloudio/vite-plugin-uni";

// ============== API 配置 ==============
// 开发环境 API 地址
const DEV_API_URL = "http://127.0.0.1:8000";
// 生产环境 API 地址（部署时修改此处）
const PROD_API_URL = "https://sourcefire.cn";

// https://vitejs.dev/config/
export default defineConfig(({ mode }) => {
  const isDev = mode === "development";

  return {
    plugins: [uni()],
    define: {
      // 注入全局 API 地址常量
      __API_BASE_URL__: JSON.stringify(isDev ? DEV_API_URL : PROD_API_URL),
      // 注入网关密钥（从环境变量读取，避免硬编码）
      __GATE_KEY__: JSON.stringify(process.env.GATE_KEY || ''),
    },
    css: {
      preprocessorOptions: {
        scss: {
          // 1. 使用现代 API
          api: 'modern-compiler', // 使用现代编译器
          // 关键：通过这个配置强制关掉所有关于 @import 的警告
          silenceDeprecations: ['import', 'legacy-js-api', 'global-builtin'],
        },
      },
    }
  };
});
