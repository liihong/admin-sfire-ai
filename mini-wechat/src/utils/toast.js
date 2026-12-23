export function toast(title) {
  uni.showToast({
    title,
    icon: 'none',
    duration: 1800,
  })
}

export function copyText(text) {
  const data = String(text || '')
  if (!data.trim()) {
    toast('没有可复制的内容')
    return
  }
  uni.setClipboardData({
    data,
    showToast: false,
    success() {
      toast('已复制')
    },
    fail() {
      toast('没复制上，长按文字选中')
    },
  })
}
