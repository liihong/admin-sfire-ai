import { ref } from 'vue'

const rechargeModalOpen = ref(false)

export function useRechargeModal() {
  function openRechargeModal() {
    rechargeModalOpen.value = true
  }

  function closeRechargeModal() {
    rechargeModalOpen.value = false
  }

  return {
    rechargeModalOpen,
    openRechargeModal,
    closeRechargeModal,
  }
}
