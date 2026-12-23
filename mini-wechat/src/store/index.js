import { reactive } from 'vue'
import { createSeed, industryLibrary } from './seed.js'
import { buildPlans } from './plans.js'
import { tweakLine } from '../data/copy.js'
import { toast, copyText } from '../utils/toast.js'

const KEY = 'zhanggui-mini-v1'

function clone(value) {
  return JSON.parse(JSON.stringify(value))
}

function blankBridge() {
  return {
    momentsMode: 'daily',
    persona: 'bro',
    dailyTopic: 'morning',
    sellProductId: '',
    overrideMoments: null,
    communityTab: 'solitaire',
    slot: '15:30',
    commProductId: '',
    overrideCommunity: null,
    campaignId: '',
  }
}

function blankState() {
  return {
    currentId: 'sichuan',
    stores: createSeed(),
    planIndex: 0,
    plans: [],
    ui: {
      generating: false,
      hint: '',
    },
    bridge: blankBridge(),
  }
}

const SEED_CAMPAIGN_IDS = new Set(['cmp1', 'cmp2', 'cmp-n1', 'cmp-s1'])

function safeLoad() {
  try {
    const raw = uni.getStorageSync(KEY)
    if (!raw) return null
    const data = typeof raw === 'string' ? JSON.parse(raw) : raw
    if (!data || !Array.isArray(data.stores) || !data.stores.length) return null
    const next = blankState()
    next.currentId = data.currentId || next.currentId
    next.stores = data.stores
    next.stores.forEach((store) => {
      store.campaigns = (store.campaigns || []).filter((item) => !SEED_CAMPAIGN_IDS.has(item.id))
    })
    next.bridge = { ...blankBridge(), ...(data.bridge || {}) }
    if (!next.stores.some((item) => item.id === next.currentId)) {
      next.currentId = next.stores[0].id
    }
    return next
  } catch (e) {
    return null
  }
}

export const state = reactive(safeLoad() || blankState())

export function currentStore() {
  return state.stores.find((item) => item.id === state.currentId) || state.stores[0]
}

function persist() {
  try {
    uni.setStorageSync(KEY, JSON.stringify({
      currentId: state.currentId,
      stores: state.stores,
      bridge: state.bridge,
    }))
  } catch (e) {
    /* 演示数据写不进本地时，页面里的状态仍然在 */
  }
}

export function allGoods(store = currentStore()) {
  return [...(store.storeDishes || []), ...(store.platformHooks || [])]
}

export function channelCount(kind) {
  const store = currentStore()
  const key = kind === 'moments' ? 'momentsCount' : 'communityCount'
  const looseKey = kind === 'moments' ? 'looseMoments' : 'looseCommunity'
  const sum = (store.campaigns || []).reduce((total, item) => total + (item[key] || 0), 0)
  return sum + (store[looseKey] || 0)
}

const TAB_SLOT = {
  broadcast: '10:30',
  solitaire: '15:30',
  welcome: '20:30',
}

export function switchStore(id) {
  const next = state.stores.find((item) => item.id === id)
  if (!next || next.id === state.currentId) return
  state.currentId = id
  state.bridge.persona = next.profile?.persona || 'bro'
  state.bridge.sellProductId = ''
  state.bridge.commProductId = ''
  state.bridge.overrideMoments = null
  state.bridge.overrideCommunity = null
  state.bridge.campaignId = ''
  state.plans = []
  persist()
  toast(`已换到${next.name}`)
}

export function addStore(name, category) {
  const id = `store-${Date.now()}`
  const store = {
    id,
    name,
    bossTitle: '老板',
    tag: category.slice(0, 2),
    profile: {
      storeName: name,
      category,
      avgPrice: '',
      persona: 'bro',
      signatureDish: '',
      signaturePrice: '',
      hookDish: '',
      hookCost: '',
      retailItem: '',
      retailCost: '',
      retailPrice: '',
      painPoints: [],
      goal: 'cash',
      customNote: '',
    },
    revenue: 0,
    saved: 0,
    scans: 0,
    newFans: 0,
    rate: 0,
    qrGift: `扫码领券，${name}到店再用`,
    wakeupScript: `最近少见你过来。我是${name}的老板，这周想吃跟我说一声，我给你留一份新鲜的。`,
    wakeupCount: 0,
    wakeupReason: '还没有要跟的熟客',
    groups: 0,
    totals: { revenue: 0, saved: 0, members: 0 },
    looseMoments: 0,
    looseCommunity: 0,
    campaigns: [],
    storeDishes: [],
    platformHooks: industryLibrary().map((item) => ({
      ...item,
      id: `${id}-${item.id}`,
    })),
  }
  state.stores.push(store)
  state.currentId = id
  state.bridge.persona = 'bro'
  state.bridge.sellProductId = ''
  state.bridge.commProductId = ''
  state.plans = []
  persist()
  return store
}

function upsertDish(store, role, patch) {
  if (!patch.title) return
  let item = store.storeDishes.find((dish) => dish.role === role)
  if (!item) {
    item = {
      id: `${store.id}-${role}`,
      role,
      source: 'store',
      synced: false,
    }
    store.storeDishes.unshift(item)
  }
  const previousTitle = item.title
  const previousMoments = item.moments
  const previousComment = item.comment
  const previousPoster = item.posterTitle
  Object.assign(item, patch, { role, source: 'store' })
  if (previousTitle && previousTitle === patch.title) {
    item.moments = previousMoments
    item.comment = previousComment
    item.posterTitle = previousPoster
  }
}

function syncDishes(store) {
  const p = store.profile
  const sign = p.signatureDish || '招牌'
  if (p.hookDish) {
    upsertDish(store, 'hook', {
      badge: '引流钩子',
      title: p.hookDish,
      desc: '用来拉新，限到店核销',
      cost: Number(p.hookCost) || 0,
      price: 0.01,
      orig: Math.max(1, Math.round((Number(p.hookCost) || 0) * 3.5)),
      profitLabel: '带一桌正餐',
      mathTip: `拉 30 桌，大约带动 ¥${Math.round((Number(p.avgPrice) || 0) * 30).toLocaleString('en-US')}`,
      posterTitle: `老板请客：1 分钱吃${p.hookDish}`,
      limitText: '限 30 份',
      moments: `我留了 30 份 1 分钱${p.hookDish}给老朋友。想吃${sign}的，领了直接来。`,
      comment: '海报上的码就能领，到店报手机尾号',
    })
  }
  if (p.retailItem) {
    upsertDish(store, 'retail', {
      badge: '零售增项',
      title: p.retailItem,
      desc: '可以带回家',
      cost: Number(p.retailCost) || 0,
      price: Number(p.retailPrice) || 0,
      orig: Number(p.retailPrice) || 0,
      profitLabel: '不占座位',
      mathTip: `按日常价 ¥${Number(p.retailPrice) || 0} 卖`,
      posterTitle: `${p.retailItem}可以带回家`,
      limitText: '今天现备',
      moments: `老客老问${p.retailItem}单独卖不卖。我备了一批，挂到自己的小程序里了。`,
      comment: '海报上的码就能订',
    })
  }
}

export function saveProfile(profile) {
  const store = currentStore()
  store.profile = { ...store.profile, ...profile }
  if (store.profile.storeName) {
    store.name = store.profile.storeName
  }
  if (store.profile.category) {
    store.tag = store.profile.category.slice(0, 2)
  }
  state.bridge.persona = store.profile.persona || state.bridge.persona
  syncDishes(store)
  persist()
}

let hintTimer = null
let genTimer = null

export function beginGenerate() {
  const store = currentStore()
  const profile = store.profile || {}
  if (!String(profile.storeName || '').trim() || !String(profile.hookDish || '').trim()) {
    toast('先补上店名和引流菜')
    uni.navigateTo({ url: '/pages/wizard/index' })
    return
  }
  if (state.ui.generating) return
  const hints = [
    `正在读「${profile.storeName}」人均 ¥${profile.avgPrice}`,
    `正在核算「${profile.hookDish}」成本 ¥${profile.hookCost}`,
    `正在按「${profile.retailItem || '增项'}」拼 3 套方案`,
  ]
  state.ui.generating = true
  state.ui.hint = hints[0]
  let index = 0
  clearInterval(hintTimer)
  clearTimeout(genTimer)
  hintTimer = setInterval(() => {
    index = (index + 1) % hints.length
    state.ui.hint = hints[index]
  }, 450)
  genTimer = setTimeout(() => {
    clearInterval(hintTimer)
    state.plans = buildPlans(profile, store)
    state.planIndex = 0
    state.ui.generating = false
    state.ui.hint = ''
    uni.navigateTo({ url: '/pages/plans/index' })
  }, 1500)
}

export function adoptPlan(index) {
  const plan = state.plans[index]
  const store = currentStore()
  if (!plan) return
  store.campaigns.unshift({
    id: `cmp-${Date.now()}`,
    title: plan.trackTitle,
    status: 'running',
    totalDays: 14,
    currentDay: 1,
    stageName: '第 1 阶段 · 刚开始',
    momentsCount: 0,
    communityCount: 0,
    productId: plan.productId || '',
    angleIndex: 0,
    dailyAngles: plan.angles,
  })
  persist()
  toast('已放进 14 天追踪')
  uni.switchTab({ url: '/pages/home/index' })
}

export function useAngle(campaignId, channel) {
  const store = currentStore()
  const campaign = (store.campaigns || []).find((item) => item.id === campaignId)
  if (!campaign) return
  const angles = campaign.dailyAngles || []
  const angle = angles[campaign.angleIndex % Math.max(angles.length, 1)]
  state.bridge.campaignId = campaignId
  if (channel === 'moments') {
    state.bridge.momentsMode = 'sell'
    state.bridge.sellProductId = campaign.productId || ''
    state.bridge.overrideMoments = angle
      ? { body: angle.momentsCopy, comment: angle.momentsComment }
      : null
    persist()
    toast('已带上今天这个角度')
    uni.switchTab({ url: '/pages/moments/index' })
    return
  }
  state.bridge.communityTab = 'solitaire'
  state.bridge.slot = '15:30'
  state.bridge.commProductId = campaign.productId || ''
  state.bridge.overrideCommunity = angle ? angle.communityCopy : ''
  persist()
  toast('已带上今天这个角度')
  uni.switchTab({ url: '/pages/community/index' })
}

export function openSell(productId) {
  state.bridge.momentsMode = 'sell'
  state.bridge.sellProductId = productId
  state.bridge.overrideMoments = null
  state.bridge.campaignId = ''
  persist()
  uni.switchTab({ url: '/pages/moments/index' })
}

export function setMomentsMode(mode) {
  state.bridge.momentsMode = mode
  state.bridge.overrideMoments = null
  persist()
}

export function setPersona(id) {
  state.bridge.persona = id
  state.bridge.overrideMoments = null
  persist()
}

export function setDailyTopic(id) {
  state.bridge.dailyTopic = id
  state.bridge.overrideMoments = null
  persist()
}

export function pickSellProduct(id) {
  state.bridge.sellProductId = id
  state.bridge.overrideMoments = null
  persist()
}

export function regenerateMoments(body, comment) {
  state.bridge.overrideMoments = {
    body: tweakLine(body),
    comment,
  }
  persist()
  toast('已换成另一种说法')
}

export function swapPhoto(body, comment) {
  state.bridge.overrideMoments = {
    body: tweakLine(body),
    comment,
  }
  persist()
  toast('已换一张实拍，文案跟着改了')
}

export function setCommunity(tab) {
  state.bridge.communityTab = tab
  state.bridge.slot = TAB_SLOT[tab] || state.bridge.slot
  persist()
}

export function pickCommProduct(id) {
  state.bridge.commProductId = id
  state.bridge.overrideCommunity = null
  persist()
}

function bump(kind) {
  const store = currentStore()
  const id = state.bridge.campaignId
  const productId = kind === 'moments' ? state.bridge.sellProductId : state.bridge.commProductId
  let campaign = (store.campaigns || []).find((item) => item.id === id)
  if (!campaign && productId) {
    campaign = store.campaigns.find((item) => item.productId === productId)
  }
  if (!campaign) {
    campaign = store.campaigns.find((item) => item.status === 'running') || store.campaigns[0]
  }
  if (campaign) {
    if (campaign.status !== 'running') campaign.status = 'running'
    if (kind === 'moments') campaign.momentsCount += 1
    else campaign.communityCount += 1
  } else if (kind === 'moments') {
    store.looseMoments = (store.looseMoments || 0) + 1
  } else {
    store.looseCommunity = (store.looseCommunity || 0) + 1
  }
  if (kind === 'moments') state.bridge.overrideMoments = null
  else state.bridge.overrideCommunity = null
  persist()
}

export function checkIn(kind, text) {
  bump(kind)
  copyText(text)
}

export function markSynced(id) {
  const store = currentStore()
  const item = allGoods(store).find((goods) => goods.id === id)
  if (!item || item.synced) return
  item.synced = true
  persist()
  toast('已记到本店清单')
}
