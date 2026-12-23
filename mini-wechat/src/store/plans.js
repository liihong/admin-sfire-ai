import { moneyGrouped, moneyPlain } from '../utils/format.js'

function leadOf(persona) {
  if (persona === 'sis') return '跟老熟人们唠句实在话，'
  if (persona === 'young') return '这周我亲自盯后厨备了一批货，'
  return '熟悉我的老朋友都知道，咱家不爱搞虚的折扣，'
}

function laterAngles(profile, comment) {
  const hook = profile.hookDish || '这道菜'
  const sign = profile.signatureDish || '招牌'
  return [
    {
      dayTag: '第 4 天',
      angleTitle: '改晒到店实况，不发同一张海报',
      photoTip: `拍刚上桌的${hook}，带上桌号`,
      momentsCopy: `前几天的福利已经有老熟人来了。${sign}分量还是那样。这周还有名额，有空直接过来。`,
      momentsComment: comment,
      communityCopy: `前几天领了福利的，今天已经来吃了。还没领的群里接一下，我给留货。`,
    },
    {
      dayTag: '第 6 天',
      angleTitle: '晒早上备料，顺口提一句还剩多少',
      photoTip: '拍案板，或刚出锅冒热气的画面',
      momentsCopy: '早上我就到店里盯备料了。新鲜不新鲜，老客一口就知道。朋友圈这份福利还剩最后几个名额。',
      momentsComment: comment,
      communityCopy: '刚备好今天的新鲜食材。本周这档还剩最后几个名额，想吃的群里喊我。',
    },
  ]
}

function pack(profile, first, productId) {
  return {
    ...first,
    productId: productId || '',
    angles: [
      {
        dayTag: '第 1 天',
        angleTitle: '先把这套福利说清楚',
        photoTip: first.photoTip,
        momentsCopy: first.moments,
        momentsComment: first.comment,
        communityCopy: first.community,
      },
      ...laterAngles(profile, first.comment),
    ],
  }
}

export function buildPlans(profile, store) {
  const p = profile || {}
  const avg = Number(p.avgPrice) || 0
  const rechargeBase = avg >= 50 ? 500 : avg >= 30 ? 200 : 99
  const rechargeGift = avg >= 50 ? 100 : avg >= 30 ? 40 : 20
  const hookCost = Number(p.hookCost) || 0
  const retailCost = Number(p.retailCost) || 0
  const retailPrice = Number(p.retailPrice) || 0
  const sigPrice = Number(p.signaturePrice) || 0
  const retailPromo = Math.max(retailCost + 10, Math.round(retailPrice * 0.78) || 0)
  const pain = (p.painPoints && p.painPoints[0]) || '想把老客再请回来'
  const lead = leadOf(p.persona)
  const hookName = p.hookDish || '引流菜'
  const retailName = p.retailItem || '店里的增项'
  const sigName = p.signatureDish || '招牌菜'
  const storeName = p.storeName || store.name
  const note = p.customNote ? `（${p.customNote}）` : ''
  const giftRate = rechargeBase ? ((retailCost / rechargeBase) * 100).toFixed(1) : '0.0'
  const hook = (store.storeDishes || []).find((item) => item.role === 'hook')
  const retail = (store.storeDishes || []).find((item) => item.role === 'retail')

  const planCash = pack(p, {
    name: '储值锁客',
    styleTag: '方案一 · 储值锁客型',
    title: `${storeName}老客储值：充 ${rechargeBase} 得 ${rechargeBase + rechargeGift}，再送${retailName}`,
    mechanism: `针对「${pain}」。不直接打折。充 ¥${moneyPlain(rechargeBase)} 到账 ¥${moneyPlain(rechargeBase + rechargeGift)}，当餐能用，再送 1 份日常卖 ¥${moneyPlain(retailPrice)} 的${retailName}。`,
    math: `赠品${retailName}成本 ¥${moneyPlain(retailCost)}，大约是储值额的 ${giftRate}%。钱进自己的店，不经平台抽成。`,
    roi: `20 席大约先收回 ¥${moneyGrouped(rechargeBase * 20)}`,
    posterTitle: `充 ${rechargeBase} 得 ${rechargeBase + rechargeGift}，再送${retailName}`,
    photoName: retailName,
    price: rechargeBase,
    orig: rechargeBase + rechargeGift + retailPrice,
    limit: '限 20 席 · 余额一直能用',
    photoTip: `拍刚装好的${retailName}`,
    moments: `${lead}这周我留了 20 个老客储值名额，充 ${rechargeBase} 直接到账 ${rechargeBase + rechargeGift}，再送一份${retailName}带回去。${note}`.trim(),
    comment: '海报上的码就能充，当餐能用，报我名字就行',
    community: `@所有人 ${storeName}这周给老熟人留了 20 个名额。充 ${rechargeBase} 到账 ${rechargeBase + rechargeGift}，再送一份${retailName}。想要的接龙。\n\n#接龙 充${rechargeBase}送${retailName}\n1. 王姐 1份\n2. `,
    trackTitle: `${storeName}充${rechargeBase}得${rechargeBase + rechargeGift}（14天）`,
  }, retail?.id || '')

  const planHook = pack(p, {
    name: '低成本引流',
    styleTag: '方案二 · 低成本引流型',
    title: `1 分钱领${hookName}，带一桌${sigName}`,
    mechanism: `用成本 ¥${moneyPlain(hookCost)} 的${hookName}当钩子，限 30 份，只给到店核销。顺手带上招牌${sigName}（¥${moneyPlain(sigPrice)}）。`,
    math: `一桌引流成本大约 ¥${moneyPlain(hookCost)}。按人均 ¥${moneyPlain(avg)} 算，一桌能带回 ¥${moneyPlain(avg)} 以上的实收。`,
    roi: `30 桌大约带动 ¥${moneyGrouped(avg * 30)}`,
    posterTitle: `老板请客：1 分钱吃${hookName}`,
    photoName: hookName,
    price: 0.01,
    orig: Math.max(1, Math.round(hookCost * 3.5) || sigPrice),
    limit: `限 30 份 · 配${sigName}`,
    photoTip: `拍${hookName}的特写，少摆海报`,
    moments: `${lead}我留了 30 份 1 分钱${hookName}给老朋友。不想点外卖的，领了直接来吃${sigName}。${note}`.trim(),
    comment: '海报上的码就能领，到店报手机尾号',
    community: `@所有人 今天给群里留 30 份 1 分钱${hookName}。过来吃${sigName}的直接加上。先接先留。\n\n#接龙 1分钱${hookName}\n1. 3栋李姐 1份\n2. `,
    trackTitle: `1分钱${hookName}（14天）`,
  }, hook?.id || '')

  const planRetail = pack(p, {
    name: '零售增项',
    styleTag: '方案三 · 零售增项型',
    title: `${retailName}给老客带回家`,
    mechanism: `把堂食的口碑带到家里。成本 ¥${moneyPlain(retailCost)} 的${retailName}，日常卖 ¥${moneyPlain(retailPrice)}，这档老客价 ¥${moneyPlain(retailPromo)}。不占座位。`,
    math: `一份大约净下 ¥${moneyPlain(Math.max(0, retailPromo - retailCost))}。群里接龙就能出，不用等翻台。`,
    roi: `50 份大约增收 ¥${moneyGrouped(Math.max(0, retailPromo - retailCost) * 50)}`,
    posterTitle: `老客要的${retailName}，今天能带回家`,
    photoName: retailName,
    price: retailPromo,
    orig: retailPrice,
    limit: '限 50 份 · 到店自提',
    photoTip: `拍${retailName}装好的样子`,
    moments: `${lead}老客老问${retailName}单独卖不卖。我备了 50 份，挂到自己的小程序里了。${note}`.trim(),
    comment: '两份更划算，海报上的码就能订',
    community: `@所有人 好多邻居问的${retailName}，今天现备了 50 份。日常 ¥${moneyPlain(retailPrice)}，群里 ¥${moneyPlain(retailPromo)}。接龙我给留。\n\n#接龙 ${retailName}\n1. 张先生 2份\n2. `,
    trackTitle: `${retailName}老客价（14天）`,
  }, retail?.id || '')

  return [planCash, planHook, planRetail]
}
