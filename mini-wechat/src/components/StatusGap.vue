<template>
  <view :style="{ height: height + 'px' }" />
</template>

<script setup>
import { statusBarHeight } from '../utils/sys.js'

const height = statusBarHeight()
</script>
