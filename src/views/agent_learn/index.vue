<script setup lang="ts">
import { ref } from 'vue';
import { http } from '@/api/request';

defineOptions({ name: 'AgentAssistantLearn' });
const result = ref('尚未检查');
async function check() {
  try {
    const response = await fetch('/api/agent-learn/health');
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    result.value = JSON.stringify(await response.json());
  } catch (error) {
    result.value = error instanceof Error ? error.message : '连接失败';
  }
}
async function checkLogin() {
  try {
    // baseURL 已是 /api，这里只写 /agent-learn/meta。
    // http 的请求拦截器会读取已保存的 token 并添加 Authorization。
    const data = await http.get('/agent-learn/meta');
    result.value = JSON.stringify(data, null, 2);
  } catch (error) {
    result.value = error instanceof Error ? error.message : '身份检查失败';
  }
}
</script>
<template>
  <section>
    <h1>我的智能助手</h1>
    <button @click="check">检查 Python 服务</button>
    <button @click="checkLogin">检查 登录</button>
    <pre>{{ result }}</pre>
  </section>
</template>
