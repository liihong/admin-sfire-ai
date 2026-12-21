/**
 * 封面画布合成。字号、位置和阴影按已确认原型，不另起一套排版。
 */
import { sampleCoverSrc } from './samplePack'
import type { CoverCandidate } from './types'

export interface CoverPaintInput {
  candidate: CoverCandidate
  ratio: '3:4' | '9:16'
  scale: number
  y: number
  photo?: string | null
  placeholder?: boolean
  type?: 'full' | 'plain' | 'title'
}

function candidateIndex(id: CoverCandidate['id']): number {
  return id === 'B' ? 1 : id === 'C' ? 2 : 0
}

export async function paintCover(canvas: HTMLCanvasElement, input: CoverPaintInput): Promise<void> {
  const width = 1080
  const height = input.ratio === '9:16' ? 1920 : 1440
  canvas.width = width
  canvas.height = height
  const ctx = canvas.getContext('2d')
  if (!ctx) return
  ctx.clearRect(0, 0, width, height)
  const type = input.type ?? 'full'
  if (type !== 'title' && input.placeholder && !input.photo) {
    const wash = ctx.createLinearGradient(0, 0, width, height)
    wash.addColorStop(0, ['#bd8b54', '#678379', '#9f6549'][candidateIndex(input.candidate.id)]!)
    wash.addColorStop(1, '#202733')
    ctx.fillStyle = wash
    ctx.fillRect(0, 0, width, height)
  } else if (type !== 'title') {
    const image = new Image()
    image.src = input.photo || sampleCoverSrc(input.ratio, candidateIndex(input.candidate.id))
    try {
      await image.decode()
      const fit = Math.max(width / image.width, height / image.height)
      ctx.drawImage(image, (width - image.width * fit) / 2, (height - image.height * fit) / 2, image.width * fit, image.height * fit)
    } catch {
      throw new Error('底图无法读取，请重新选择照片')
    }
  }
  if (type === 'plain') return
  const y = height * (input.y / 100)
  const draw = (text: string, size: number, top: number, color: string, x: number) => {
    let fitted = size * (input.scale / 100)
    ctx.font = `900 ${fitted}px "PingFang SC","Microsoft YaHei",sans-serif`
    fitted *= Math.min(1, 945 / Math.max(1, ctx.measureText(text).width))
    ctx.font = `900 ${fitted}px "PingFang SC","Microsoft YaHei",sans-serif`
    ctx.shadowColor = 'rgba(0,0,0,.70)'
    ctx.shadowBlur = 21
    ctx.shadowOffsetY = 9
    ctx.fillStyle = color
    ctx.textAlign = 'center'
    ctx.fillText(text, x, top)
  }
  draw(input.candidate.line1.text, 116, y, '#ffffff', 486)
  draw(input.candidate.line2.text, 150, y + input.scale * 1.69, input.candidate.line2.color, 569)
}

export async function coverDataUrl(input: CoverPaintInput, mime = 'image/jpeg'): Promise<string> {
  const canvas = document.createElement('canvas')
  await paintCover(canvas, input)
  return canvas.toDataURL(mime, 0.84)
}
