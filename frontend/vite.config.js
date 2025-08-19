/**
 * Vite配置 - VnPy Web Frontend
 * 配置开发服务器和构建选项
 */

import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { resolve } from 'path'
import AutoImport from 'unplugin-auto-import/vite'
import Components from 'unplugin-vue-components/vite'
import { ElementPlusResolver } from 'unplugin-vue-components/resolvers'

export default defineConfig({
  base: '/',
  plugins: [
    vue(),
    
    // 自动导入Element Plus和Vue APIs
    AutoImport({
      resolvers: [ElementPlusResolver()],
      imports: ['vue', 'vue-router', 'pinia']
    }),
    
    // 自动注册Element Plus组件
    Components({
      resolvers: [ElementPlusResolver()]
    })
  ],

  // 路径别名
  resolve: {
    alias: {
      '@': resolve(__dirname, 'src'),
      '@config': resolve(__dirname, 'config'),
      '@components': resolve(__dirname, 'src/components'),
      '@views': resolve(__dirname, 'src/views'),
      '@utils': resolve(__dirname, 'src/utils'),
      '@api': resolve(__dirname, 'src/api'),
      '@assets': resolve(__dirname, 'src/assets'),
      '@store': resolve(__dirname, 'src/store')
    }
  },

  // 开发服务器配置
  server: {
    host: 'localhost', // 安全：只监听本地
    port: 3000,
    open: true,
    historyApiFallback: {
      index: '/index.html'
    },
    
    // 代理配置 - 连接到后端API
    proxy: {
      '/api': {
        target: process.env.VITE_API_BASE_URL || 'http://localhost:8006',
        changeOrigin: true,
        secure: false
      },
      
      // WebSocket代理
      '/ws': {
        target: process.env.VITE_WS_URL || 'ws://localhost:8006',
        ws: true,
        changeOrigin: true
      }
    }
  },

  // 构建配置
  build: {
    target: 'es2015',
    outDir: 'dist',
    assetsDir: 'assets',
    
    // 代码分割
    rollupOptions: {
      output: {
        manualChunks: {
          'vue-vendor': ['vue', 'vue-router', 'pinia'],
          'ui-vendor': ['element-plus', '@element-plus/icons-vue'],
          'chart-vendor': ['echarts', 'vue-echarts'],
          'utils-vendor': ['axios', 'dayjs']
        }
      }
    },
    
    // 压缩选项
    minify: 'terser',
    terserOptions: {
      compress: {
        drop_console: true,
        drop_debugger: true
      }
    }
  }
})
