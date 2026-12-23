<template>
  <view class="page page-dock">
    <SubNav title="新增门店" back-text="关闭" />
    <view class="stack">
      <uni-forms ref="formRef" :model="form" :rules="rules" label-width="0">
        <view class="card">
          <uni-forms-item name="name" label="">
            <text class="field-label">店名</text>
            <Field v-model="form.name" name="name" placeholder="例如：蜀香小馆（高新店）" />
          </uni-forms-item>
          <text class="field-label gap24">品类</text>
          <view class="grid">
            <Chip
              v-for="item in CATEGORIES"
              :key="item"
              :title="item"
              :selected="form.category === item"
              @pick="form.category = item"
            />
          </view>
        </view>
      </uni-forms>
      <view v-if="error" class="alert">{{ error }}</view>
    </view>
    <view class="dock">
      <PressBtn type="primary" block @click="save">保存</PressBtn>
    </view>
  </view>
</template>

<script setup>
import { reactive, ref } from 'vue'
import SubNav from '../../components/SubNav.vue'
import Field from '../../components/Field.vue'
import Chip from '../../components/Chip.vue'
import PressBtn from '../../components/PressBtn.vue'
import { CATEGORIES } from '../../data/options.js'
import { addStore } from '../../store/index.js'
import { toast } from '../../utils/toast.js'

const formRef = ref(null)
const error = ref('')
const form = reactive({
  name: '',
  category: CATEGORIES[0],
})
const rules = {
  name: {
    rules: [{ required: true, errorMessage: '先写上门店名称' }],
  },
}

async function save() {
  error.value = ''
  if (formRef.value && typeof formRef.value.setValue === 'function') {
    formRef.value.setValue('name', form.name)
  }
  try {
    if (formRef.value) await formRef.value.validate()
  } catch (e) {
    error.value = '先写上门店名称'
    return
  }
  if (!String(form.name).trim()) {
    error.value = '先写上门店名称'
    return
  }
  addStore(String(form.name).trim(), form.category)
  toast('已加上这家店')
  uni.redirectTo({ url: '/pages/store/switch' })
}
</script>

<style scoped>
.grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16rpx;
}
</style>
