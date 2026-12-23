import fs from 'node:fs'
import path from 'node:path'
import { defineConfig } from 'vite'
import uni from '@dcloudio/vite-plugin-uni'

const moduleTag = /Object\.defineProperty\(exports,\s*Symbol\.toStringTag,\s*\{\s*value:\s*["']Module["']\s*\}\);?\r?\n?/g

function stripModuleTag(dir) {
  if (!dir || !fs.existsSync(dir)) return
  for (const name of fs.readdirSync(dir)) {
    if (name === 'node_modules' || name === 'node-modules') continue
    const file = path.join(dir, name)
    const stat = fs.statSync(file)
    if (stat.isDirectory()) {
      stripModuleTag(file)
      continue
    }
    if (!name.endsWith('.js')) continue
    const code = fs.readFileSync(file, 'utf8')
    const next = code.replace(moduleTag, '')
    if (next !== code) fs.writeFileSync(file, next)
  }
}

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [
    uni(),
    {
      name: 'wx-strip-module-tag',
      enforce: 'post',
      writeBundle() {
        const out = process.env.UNI_OUTPUT_DIR || path.resolve('dist/dev/mp-weixin')
        stripModuleTag(out)
        for (const name of ['project.config.json', 'project.private.config.json']) {
          const file = path.join(out, name)
          if (!fs.existsSync(file)) continue
          const json = JSON.parse(fs.readFileSync(file, 'utf8'))
          json.setting = Object.assign({}, json.setting, {
            es6: false,
            enhance: false,
            disableSWC: true,
          })
          fs.writeFileSync(file, JSON.stringify(json, null, 2))
        }
      },
    },
  ],
  build: {
    rollupOptions: {
      output: {
        generatedCode: {
          symbols: false,
        },
      },
    },
  },
  server: {
    host: '127.0.0.1',
    port: 5176,
    strictPort: true,
  },
})
