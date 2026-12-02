import { fileURLToPath, URL } from 'node:url';
import { defineConfig, loadEnv } from 'vite';
import vue from '@vitejs/plugin-vue';
import { resolve } from 'node:path';

export default defineConfig(({ mode }) => {
  // DEV_* 仅供 Vite 读取代理地址，不作为浏览器中的 VITE_* 变量发布。
  const env = loadEnv(mode, process.cwd(), 'DEV_');
  const apiTarget = env.DEV_API_PROXY_TARGET || 'http://127.0.0.1:8080';
  const agentTarget = env.DEV_AGENT_PROXY_TARGET || apiTarget;
  const agentLearnTarget = env.DEV_AGENT_LEARN_PROXY_TARGET || apiTarget;

  return {
    plugins: [vue()],
    resolve: {
      alias: {
        '@': fileURLToPath(new URL('./src', import.meta.url)),
      },
    },
    css: {
      preprocessorOptions: {
        less: {
          javascriptEnabled: true,
          additionalData: `@import "${resolve(__dirname, 'src/styles/variables.less').replace(/\\/g, '/')}";`,
        },
      },
    },
    server: {
      port: 5173,
      host: '0.0.0.0',
      open: false,
      proxy: {
        // 默认统一进入新 Docker Nginx，再由它分发到容器内的 Express / Agent。
        // 保留两个可配置目标，便于显式切回独立的本机后端调试。
        '/api/agent-learn': {
          target: agentLearnTarget,
          changeOrigin: true,
        },
        '/api/agent': {
          target: agentTarget,
          changeOrigin: true,
        },
        '/api': {
          target: apiTarget,
          changeOrigin: true,
        },
      },
    },
    build: {
      chunkSizeWarningLimit: 1500,
      rollupOptions: {
        output: {
          manualChunks: {
            vue: ['vue', 'vue-router', 'pinia'],
            antd: ['ant-design-vue', '@ant-design/icons-vue'],
          },
        },
      },
    },
  };
});
