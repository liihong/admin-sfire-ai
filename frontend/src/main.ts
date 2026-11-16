import { createApp } from 'vue'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import zhCn from 'element-plus/es/locale/lang/zh-cn'

import '@/assets/global.css'
import '@/assets/fonts/iconfont/iconfont.css'
import { brandLogoUrl } from '@/assets/brand/logoUrl'
import App from './App.vue'
import { router } from './router'

let iconLink = document.querySelector<HTMLLinkElement>("link[rel='icon']")
if (!iconLink) {
  iconLink = document.createElement('link')
  iconLink.rel = 'icon'
  iconLink.type = 'image/png'
  document.head.appendChild(iconLink)
}
iconLink.href = brandLogoUrl

const app = createApp(App)
app.use(ElementPlus, { locale: zhCn })
app.use(router)
app.mount('#app')
