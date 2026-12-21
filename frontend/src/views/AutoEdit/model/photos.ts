// 照片以 Blob 保存在本机。版本只引用 id，避免把整张照片重复写入任务 JSON。
import { ref, watch } from 'vue'

async function photoStore<T>(mode: IDBTransactionMode, action: (store: IDBObjectStore) => IDBRequest<T>): Promise<T> {
  return new Promise((resolve, reject) => {
    const db = indexedDB.open('sf_auto_edit_demo_photos', 1)
    db.onupgradeneeded = () => db.result.createObjectStore('photos')
    db.onerror = () => reject(db.error)
    db.onsuccess = () => {
      const tx = db.result.transaction('photos', mode)
      const request = action(tx.objectStore('photos'))
      tx.oncomplete = () => resolve(request.result)
      tx.onabort = () => reject(tx.error)
      db.result.close()
    }
  })
}

export async function savePhoto(file: File) {
  const id = crypto.randomUUID()
  const probe = new Image()
  probe.src = URL.createObjectURL(file)
  try {
    await probe.decode()
    await photoStore('readwrite', store => store.put(file, id))
    return id
  } finally {
    URL.revokeObjectURL(probe.src)
  }
}

export function removePhoto(id: string) {
  void photoStore('readwrite', store => store.delete(id)).catch(() => undefined)
}

export function usePhoto(source: () => string | undefined) {
  const photo = ref<string | null>(null)
  const error = ref(false)
  watch(source, async (id, _, cleanup) => {
    photo.value = null
    error.value = false
    if (!id) return
    let active = true
    let url = ''
    cleanup(() => {
      active = false
      if (url) URL.revokeObjectURL(url)
    })
    try {
      const file = await photoStore<Blob>('readonly', store => store.get(id))
      if (active) photo.value = url = URL.createObjectURL(file)
    } catch {
      if (active) error.value = true
    }
  }, { immediate: true })
  return { photo, error }
}
