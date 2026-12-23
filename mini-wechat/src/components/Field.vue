<template>
  <view class="wrap" :class="{ focus }">
    <textarea
      v-if="textarea"
      class="area"
      :value="text"
      :placeholder="placeholder"
      placeholder-class="ph"
      @input="onInput"
      @focus="focus = true"
      @blur="focus = false"
    />
    <input
      v-else
      class="field"
      :value="text"
      :placeholder="placeholder"
      placeholder-class="ph"
      @input="onInput"
      @focus="focus = true"
      @blur="focus = false"
    />
  </view>
</template>

<script setup>
import { computed, inject, onMounted, ref, watch } from 'vue'

const props = defineProps({
  modelValue: { type: [String, Number], default: '' },
  name: { type: String, default: '' },
  placeholder: { type: String, default: '' },
  textarea: { type: Boolean, default: false },
})

const emit = defineEmits(['update:modelValue'])
const uniForm = inject('uniForm', null)
const focus = ref(false)
const text = computed(() => (props.modelValue === null || props.modelValue === undefined ? '' : String(props.modelValue)))

function push(value) {
  if (uniForm && props.name && typeof uniForm.setValue === 'function') {
    uniForm.setValue(props.name, value)
  }
}

function onInput(event) {
  const value = event.detail.value
  emit('update:modelValue', value)
  push(value)
}

onMounted(() => push(text.value))
watch(text, (value) => push(value))
</script>

<style scoped>
.wrap.focus .field,
.wrap.focus .area {
  border-color: #EA580C;
}
</style>
