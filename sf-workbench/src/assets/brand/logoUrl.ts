/** 站点 Logo：走 Vite 资源管道输出为 /assets/logo-*.png，避免依赖根路径 /logo.png（易被 SPA 回退成 HTML 或命中 CDN 旧文件）。 */
import url from './logo.png'
export const brandLogoUrl = url
