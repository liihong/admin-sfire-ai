const DAILY = {
  morning: {
    bro: {
      body: '早上六点半货刚到，我蹲门口一筐筐挑的鲜货。做餐饮没啥诀窍，食材新不新鲜，熟客第一口就能吃出来。准备开火备午市了。',
      comment: '今天刚到了一批特别嫩的鲜货，中午来吃饭的老朋友进店喊我一声',
    },
    sis: {
      body: '六点半就到店里接货啦，每一筐菜我都亲自翻过一遍才放心进后厨。咱们做吃食的，就跟给自家孩子做饭一样，马虎不得。',
      comment: '中午过来吃饭的姐妹报我名字，送一碗刚熬好的冰粉',
    },
    young: {
      body: '06:30，今天第一批鲜货刚进店。挑食材这种事还是得自己盯着才踏实，准备开火备料了。',
      comment: '午市 11 点半准时开餐，留位直接发我',
    },
  },
  prep: {
    bro: {
      body: '熬这锅底料站灶台边搅了快两小时，胳膊都酸了。偷懒用半成品省事，但老客嘴刁，一吃就知道不是那个味。',
      comment: '刚出锅的头锅料最香，中午过来尝尝鲜',
    },
    sis: {
      body: '从早上九点到现在，光挑拣配料就花了两个多钟头。虽然费功夫，但看着锅里咕嘟咕嘟冒香气，心里就特别踏实。',
      comment: '今天多备了几份招牌菜，想吃的提前跟我说一声',
    },
    young: {
      body: '花了两个小时慢火熬底料，火候差一点香味就出不来。费时间，但值得。',
      comment: '今天午市限量，建议提前留位',
    },
  },
  test: {
    bro: {
      body: '下午空档期在后厨折腾了道新菜，我自己先吃了半盘，味道挺正的，就是辣度还得再微调一下。',
      comment: '晚上留了 5 份试吃，有空过来的老熟人帮我把把关',
    },
    sis: {
      body: '趁着下午店里不忙，试做了个新口味。我自己嘴挑，觉得还差那么一点点火候，再改一版给你们尝尝。',
      comment: '爱吃辣的朋友晚上过来找我，免费试吃提意见',
    },
    young: {
      body: '午后空档试新菜，味型调到第三版终于顺口了。',
      comment: '今晚留了 5 份内测，想试的直接发我',
    },
  },
  night: {
    bro: {
      body: '我把最后一桌收完，坐着歇了五分钟才起来。今天招牌菜卖得比预期多，汤底剩了一点自己喝了。明天还得早起拿货，睡了。',
      comment: '明天午市老客福利还有最后 6 个名额，需要的点我小程序领',
    },
    sis: {
      body: '刚把灶台擦干净关灯准备走，腿都站酸了。今天好几个老熟人带朋友过来捧场，忙归忙，心里真暖和。回家歇着啦。',
      comment: '明天想吃啥提前跟我说，我一早给你们留好鲜货',
    },
    young: {
      body: '灯关了，我把操作台擦完才走。每天到这个点，累，但踏实。明天继续早起拿货。',
      comment: '明天的预订已经开了，自取直接点小程序',
    },
  },
}

export function dailyCopy(topic, persona) {
  const group = DAILY[topic] || DAILY.morning
  return group[persona] || group.bro
}

export function sellCopy(persona, goods) {
  if (!goods) {
    return {
      body: '菜单还没写上。我先把菜和成本补上，再来发这条。',
      comment: '补完菜单再来复制',
    }
  }
  const lead = persona === 'sis' ? '跟大家唠句实在话，' : ''
  return {
    body: `${lead}${goods.moments || ''}`,
    comment: goods.comment || '海报上的码就能看，到店报手机尾号',
  }
}

export function tweakLine(text) {
  const raw = String(text || '')
  if (raw.includes('今天')) return raw.replace('今天', '这会儿刚')
  if (raw.includes('早上')) return raw.replace('早上', '天刚亮那会儿')
  return `${raw}熟客过来直接喊我。`
}

export function communityCopy(store, tab, goods, override) {
  if (tab === 'solitaire' && override) return override
  const boss = store.bossTitle || '老板'
  const name = store.profile?.storeName || store.name
  if (tab === 'solitaire') {
    const title = goods?.title || '今天的福利'
    const price = goods?.price ?? ''
    const orig = goods?.orig ?? ''
    const limit = goods?.limitText || '先到先得'
    return `@所有人 群里的老邻居注意啦。刚备好【${title}】，活动价 ¥${price}（原价 ¥${orig}），${limit}。先接龙先留货。\n\n#接龙 ${boss}老客专享\n1. 王姐 2份\n2. 李哥 1份\n3. 陈老师 2份\n4. `
  }
  if (tab === 'broadcast') {
    return '刚出锅的头锅。今天要过来吃饭的，群里报一下几个人、几点到，我让后厨先给你们排上，免得高峰期干等。'
  }
  return `欢迎新进群的邻居。我是${name}的${boss}。群里平时不刷屏，就播报新鲜食材，偶尔发点老客福利。想吃啥随时喊我。\n\n谢谢你把菜拍下来。看着你吃得香比啥都强。下次提前说一声，我让后厨多给你加一勺。`
}

export const COMMUNITY_TIPS = {
  solitaire: '发完接龙，下一条再发商城链接。群里造势，链接负责把钱记下。',
  broadcast: '配一段后厨冒热气的短视频，紧跟着这句话，比海报更像你本人。',
  welcome: '有人晒图就马上回一句，再发个小红包，群一下就热了。',
}

export const COMMUNITY_BLOCK_TITLE = {
  solitaire: '群话术',
  broadcast: '群话术',
  welcome: '群话术',
}
