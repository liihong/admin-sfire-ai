export const CATEGORIES = ['川湘正餐', '粉面快餐', '轻食健康', '火锅烧烤']

export const PERSONAS = [
  { id: 'bro', label: '实在大哥' },
  { id: 'sis', label: '亲切大姐' },
  { id: 'young', label: '年轻主理人' },
]

export const PAINS = [
  '美团/抖音抽成太高',
  '工作日午/晚市空桌多',
  '老客沉睡不常回头',
  '雨天/淡季客流下滑',
  '客单价低难拉高利润',
]

export const GOALS = [
  { id: 'cash', title: '快速回笼现金流', desc: '储值锁客，再带一份增项', short: '回笼现金流' },
  { id: 'wakeup', title: '低成本拉新/唤醒', desc: '用引流菜带一桌正餐', short: '拉新/唤醒老客' },
  { id: 'slowday', title: '闲时/淡季爆破', desc: '把午市和晚市空桌填上', short: '闲时/淡季爆破' },
  { id: 'newitem', title: '打爆零售增项', desc: '不止靠堂食的座位赚钱', short: '打爆零售增项' },
]

export const DAILY_TOPICS = [
  { id: 'morning', title: '早起亲自挑鲜货', desc: '06:30 · 晒食材细节' },
  { id: 'prep', title: '后厨熬料/备菜', desc: '10:00 · 晒费功夫步骤' },
  { id: 'test', title: '下午试制新菜', desc: '15:20 · 邀老客提意见' },
  { id: 'night', title: '深夜擦灶收工', desc: '22:40 · 小事引出感悟' },
]

export const SLOTS = [
  { id: '10:30', title: '10:30 午市', desc: '现炒留位播报', tab: 'broadcast' },
  { id: '15:30', title: '15:30 晚市', desc: '限量福利接龙', tab: 'solitaire' },
  { id: '20:30', title: '20:30 收尾', desc: '晒单感谢', tab: 'welcome' },
]

export const COMMUNITY_TABS = [
  { id: 'solitaire', label: '群接龙' },
  { id: 'broadcast', label: '午晚市播报' },
  { id: 'welcome', label: '迎新/晒单' },
]

export const MOMENT_TABS = [
  { id: 'daily', label: '晒日常' },
  { id: 'sell', label: '推产品' },
]

export const CATALOG_TABS = [
  { id: 'store', label: '本店引流菜 / 储值礼盒' },
  { id: 'platform', label: '行业爆品配方 / 供应链' },
]

export function goalShort(id) {
  return GOALS.find((item) => item.id === id)?.short || '回笼现金流'
}
