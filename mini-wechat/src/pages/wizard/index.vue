<template>
  <view class="page page-dock">
    <SubNav title="录入档案" back-text="关闭">
      <template #right>
        <text class="step-no num">{{ step }} / 3</text>
      </template>
    </SubNav>
    <view class="steps">
      <view v-for="(label, index) in stepLabels" :key="label" class="step" :class="stepClass(index)">
        <text>{{ label }}</text>
        <view class="mark" />
      </view>
    </view>

    <view class="stack">
      <uni-forms ref="formRef" :model="form" :rules="rules" label-width="0">
        <view v-show="step === 1" class="card">
          <uni-forms-item name="storeName" label="">
            <text class="field-label">店名</text>
            <Field v-model="form.storeName" name="storeName" placeholder="蜀香小馆" />
          </uni-forms-item>
          <text class="field-label gap24">品类</text>
          <view class="grid2">
            <Chip
              v-for="item in CATEGORIES"
              :key="item"
              :title="item"
              :selected="form.category === item"
              @pick="form.category = item"
            />
          </view>
          <uni-forms-item name="avgPrice" label="">
            <text class="field-label gap24">人均（元）</text>
            <Field v-model="form.avgPrice" name="avgPrice" placeholder="68" />
          </uni-forms-item>
          <text class="field-label gap24">口吻</text>
          <view class="grid3">
            <Chip
              v-for="item in PERSONAS"
              :key="item.id"
              :title="item.label"
              :selected="form.persona === item.id"
              @pick="form.persona = item.id"
            />
          </view>
        </view>

        <view v-show="step === 2">
          <view class="alert">写上成本，方案才会告诉你怎么送不亏、怎么搭着赚。</view>
          <view class="card">
            <text class="field-label">招牌菜和售价</text>
            <Field v-model="form.signatureDish" name="signatureDish" placeholder="招牌毛血旺" />
            <view class="gap16">
              <Field v-model="form.signaturePrice" name="signaturePrice" placeholder="售价" />
            </view>
          </view>
          <view class="card">
            <text class="field-label">引流菜和食材成本</text>
            <Field v-model="form.hookDish" name="hookDish" placeholder="现拌蒜泥白肉" />
            <view class="gap16">
              <Field v-model="form.hookCost" name="hookCost" placeholder="成本" />
            </view>
          </view>
          <view class="card">
            <text class="field-label">零售品、成本、日常售价</text>
            <Field v-model="form.retailItem" name="retailItem" placeholder="秘制红油礼盒" />
            <view class="pair gap16">
              <view class="grow">
                <Field v-model="form.retailCost" name="retailCost" placeholder="成本" />
              </view>
              <view class="grow">
                <Field v-model="form.retailPrice" name="retailPrice" placeholder="日常售价" />
              </view>
            </view>
          </view>
        </view>

        <view v-show="step === 3" class="card">
          <text class="field-label">痛点，可多选</text>
          <view class="pains">
            <Chip
              v-for="item in PAINS"
              :key="item"
              :title="item"
              :selected="form.painPoints.includes(item)"
              @pick="togglePain(item)"
            />
          </view>
          <text class="field-label gap24">目标，选一个</text>
          <view class="grid2">
            <Chip
              v-for="item in GOALS"
              :key="item.id"
              :title="item.title"
              :desc="item.desc"
              :selected="form.goal === item.id"
              @pick="form.goal = item.id"
            />
          </view>
          <uni-forms-item name="customNote" label="">
            <text class="field-label gap24">成本备注</text>
            <Field v-model="form.customNote" name="customNote" textarea placeholder="例如：赠品成本控制在 15 元内" />
          </uni-forms-item>
        </view>
      </uni-forms>
    </view>

    <view class="dock">
      <view v-if="error" class="alert dock-alert">{{ error }}</view>
      <text v-if="state.ui.generating" class="hint dock-alert">{{ state.ui.hint }}</text>
      <view v-if="step > 1" class="pair">
        <view class="grow">
          <PressBtn type="ghost" block :disabled="state.ui.generating" @click="prev">上一步</PressBtn>
        </view>
        <view class="grow2">
          <PressBtn :type="step === 3 ? 'primary' : 'dark'" block :disabled="state.ui.generating" @click="next">
            {{ nextLabel }}
          </PressBtn>
        </view>
      </view>
      <PressBtn v-else type="dark" block @click="next">下一步</PressBtn>
    </view>
  </view>
</template>

<script setup>
import { computed, reactive, ref } from 'vue'
import SubNav from '../../components/SubNav.vue'
import Field from '../../components/Field.vue'
import Chip from '../../components/Chip.vue'
import PressBtn from '../../components/PressBtn.vue'
import { CATEGORIES, PERSONAS, PAINS, GOALS } from '../../data/options.js'
import { state, currentStore, saveProfile, beginGenerate } from '../../store/index.js'

const stepLabels = ['门店', '菜单', '现状']
const step = ref(1)
const error = ref('')
const formRef = ref(null)
const profile = currentStore().profile || {}
const form = reactive({
  storeName: profile.storeName || '',
  category: profile.category || CATEGORIES[0],
  avgPrice: profile.avgPrice === 0 || profile.avgPrice ? String(profile.avgPrice) : '',
  persona: profile.persona || 'bro',
  signatureDish: profile.signatureDish || '',
  signaturePrice: profile.signaturePrice === 0 || profile.signaturePrice ? String(profile.signaturePrice) : '',
  hookDish: profile.hookDish || '',
  hookCost: profile.hookCost === 0 || profile.hookCost ? String(profile.hookCost) : '',
  retailItem: profile.retailItem || '',
  retailCost: profile.retailCost === 0 || profile.retailCost ? String(profile.retailCost) : '',
  retailPrice: profile.retailPrice === 0 || profile.retailPrice ? String(profile.retailPrice) : '',
  painPoints: [...(profile.painPoints || [])],
  goal: profile.goal || 'cash',
  customNote: profile.customNote || '',
})

const rules = {
  storeName: { rules: [{ required: true, errorMessage: '先写上门店名称' }] },
}

const nextLabel = computed(() => {
  if (step.value === 3 && state.ui.generating) return '正在出方案'
  if (step.value === 3) return '生成 3 套方案'
  return '下一步'
})

function stepClass(index) {
  const current = index + 1
  if (current === step.value) return 'now'
  if (current < step.value) return 'done'
  return 'wait'
}

function togglePain(item) {
  const list = form.painPoints
  const at = list.indexOf(item)
  if (at >= 0) list.splice(at, 1)
  else list.push(item)
}

function numberOrBlank(value) {
  if (value === '' || value === null || value === undefined) return ''
  const num = Number(value)
  return Number.isFinite(num) ? num : ''
}

function payload() {
  return {
    storeName: String(form.storeName || '').trim(),
    category: form.category,
    avgPrice: numberOrBlank(form.avgPrice),
    persona: form.persona,
    signatureDish: String(form.signatureDish || '').trim(),
    signaturePrice: numberOrBlank(form.signaturePrice),
    hookDish: String(form.hookDish || '').trim(),
    hookCost: numberOrBlank(form.hookCost),
    retailItem: String(form.retailItem || '').trim(),
    retailCost: numberOrBlank(form.retailCost),
    retailPrice: numberOrBlank(form.retailPrice),
    painPoints: [...form.painPoints],
    goal: form.goal,
    customNote: String(form.customNote || '').trim(),
  }
}

function prev() {
  error.value = ''
  if (step.value > 1) step.value -= 1
}

async function next() {
  error.value = ''
  if (step.value === 1) {
    if (formRef.value) formRef.value.setValue('storeName', form.storeName)
    try {
      if (formRef.value) await formRef.value.validate()
    } catch (e) {
      error.value = '先写上门店名称'
      return
    }
    if (!String(form.storeName).trim()) {
      error.value = '先写上门店名称'
      return
    }
    if (form.avgPrice === '' || !Number.isFinite(Number(form.avgPrice))) {
      error.value = '写一下人均，用来算回本'
      return
    }
    step.value = 2
    return
  }
  if (step.value === 2) {
    if (!String(form.signatureDish).trim() || form.signaturePrice === '') {
      error.value = '招牌菜和售价都写上'
      return
    }
    if (!String(form.hookDish).trim() || form.hookCost === '') {
      error.value = '引流菜和成本都写上'
      return
    }
    if (!String(form.retailItem).trim() || form.retailCost === '' || form.retailPrice === '') {
      error.value = '零售品的名字、成本、售价都写上'
      return
    }
    step.value = 3
    return
  }
  saveProfile(payload())
  beginGenerate()
}
</script>

<style scoped>
.step-no {
  color: #EA580C;
  font-size: 24rpx;
  font-weight: 800;
}

.steps {
  display: flex;
  gap: 16rpx;
  padding: 16rpx 28rpx 0;
  background: #FFFFFF;
}

.step {
  flex: 1;
}

.step text {
  font-size: 26rpx;
  font-weight: 500;
  line-height: 1.35;
}

.step.now text {
  color: #EA580C;
  font-weight: 800;
}

.step.done text {
  color: #059669;
  font-weight: 700;
}

.step.wait text {
  color: #94A3B8;
}

.mark {
  height: 8rpx;
  border-radius: 8rpx;
  margin-top: 8rpx;
  background: transparent;
}

.step.now .mark {
  background: #EA580C;
}

.step.done .mark {
  background: #059669;
}

.grid2,
.grid3,
.pains {
  display: grid;
  gap: 16rpx;
}

.grid2 {
  grid-template-columns: 1fr 1fr;
}

.grid3 {
  grid-template-columns: 1fr 1fr 1fr;
}

.pains {
  grid-template-columns: 1fr;
}

.dock-alert {
  display: block;
  margin-bottom: 12rpx;
}
</style>
