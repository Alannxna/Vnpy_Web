# 🎨 VnPy Web Frontend

**现代化量化交易前端界面 - 基于Vue3 + TypeScript + Element Plus**

## 📋 项目概述

VnPy Web Frontend是专为量化交易设计的现代化前端界面，与后端的77个API完美集成，提供直观、高效的策略管理和交易监控体验。

## 🛠️ 技术栈

### 核心框架
- **Vue 3.4+** - 渐进式JavaScript框架
- **TypeScript** - 静态类型检查
- **Vite 5.0+** - 快速构建工具
- **Vue Router 4** - 路由管理
- **Pinia** - 状态管理

### UI组件库
- **Element Plus 2.4+** - 专业Vue3组件库
- **@element-plus/icons-vue** - 图标组件
- **ECharts 5.4+** - 专业图表库
- **vue-echarts** - Vue3图表组件

### 工具库
- **Axios** - HTTP请求库
- **Day.js** - 日期处理库

## 🎯 核心功能模块

### 🎛️ 策略管理界面
- **策略创建** - 可视化策略参数配置
- **策略控制** - 一键启停、批量操作
- **实时监控** - 策略状态、持仓、盈亏实时展示
- **策略编辑** - 动态调整策略参数

### 📊 数据可视化
- **K线图表** - 专业交易图表展示
- **技术指标** - MA、MACD、RSI等指标叠加
- **资金曲线** - 策略收益曲线分析
- **实时数据** - WebSocket推送，毫秒级更新

### 🎪 交易监控面板
- **账户总览** - 资金状况、风险指标
- **订单管理** - 实时订单状态跟踪
- **持仓分析** - 多维度持仓数据展示
- **盈亏统计** - 详细的收益分析报告

### 🖥️ 系统监控中心
- **服务状态** - 5个后端服务实时监控
- **性能指标** - CPU、内存、网络使用率
- **告警通知** - 异常情况及时提醒
- **日志查看** - 系统运行日志检索

## 🚀 快速开始

### 环境要求
- Node.js 16+ 
- npm 8+ 或 yarn 1.22+

### 安装和启动

```bash
# 1. 安装依赖
npm install
# 或使用yarn
yarn install

# 2. 启动开发服务器
npm run dev
# 或
yarn dev

# 3. 构建生产版本
npm run build
# 或  
yarn build

# 4. 预览生产版本
npm run preview
# 或
yarn preview
```

### 开发服务器
启动后访问: http://localhost:3000

## 📁 项目结构

```
frontend/
├── 📁 public/                # 静态资源
│   ├── favicon.ico
│   └── index.html
│
├── 📁 src/                   # 源代码
│   ├── 📁 api/              # API接口层
│   │   ├── vnpy-api.js      # VnPy API客户端
│   │   └── websocket.js     # WebSocket管理
│   │
│   ├── 📁 components/       # 可复用组件
│   │   ├── StrategyManager.vue    # 策略管理组件
│   │   ├── TradingChart.vue       # 交易图表组件
│   │   ├── OrderPanel.vue         # 订单面板组件
│   │   └── SystemMonitor.vue      # 系统监控组件
│   │
│   ├── 📁 views/            # 页面视图
│   │   ├── Dashboard.vue          # 主仪表板
│   │   ├── Strategy.vue           # 策略管理页
│   │   ├── Trading.vue            # 交易监控页
│   │   └── Monitor.vue            # 系统监控页
│   │
│   ├── 📁 store/            # Pinia状态管理
│   │   ├── strategy.js            # 策略状态
│   │   ├── trading.js             # 交易状态
│   │   └── user.js                # 用户状态
│   │
│   ├── 📁 router/           # Vue Router路由
│   │   └── index.js
│   │
│   ├── 📁 utils/            # 工具函数
│   │   ├── format.js              # 数据格式化
│   │   ├── websocket.js           # WebSocket工具
│   │   └── validation.js          # 数据验证
│   │
│   ├── 📁 assets/           # 静态资源
│   │   ├── images/
│   │   └── icons/
│   │
│   ├── 📁 styles/           # 样式文件
│   │   ├── variables.scss         # SCSS变量
│   │   ├── mixins.scss           # SCSS混入
│   │   └── global.scss            # 全局样式
│   │
│   ├── App.vue              # 根组件
│   └── main.js              # 应用入口
│
├── 📁 config/               # 配置文件
│   └── api.config.js        # API配置
│
├── 📄 package.json          # 项目依赖
├── 📄 vite.config.js        # Vite配置
├── 📄 tsconfig.json         # TypeScript配置
└── 📄 README.md             # 项目文档
```

## 🔌 API集成

### 后端API对接 (77个端点)
```javascript
// VnPy核心API (32个)
import { VnPyCoreAPI } from '@/api/vnpy-api'

// 获取引擎状态
const status = await VnPyCoreAPI.getEngineStatus()

// 策略管理API (19个)
import { StrategyAPI } from '@/api/vnpy-api'

// 获取策略列表
const strategies = await StrategyAPI.getStrategies()
```

### WebSocket实时连接
```javascript
import { WebSocketManager } from '@/api/vnpy-api'

// 连接WebSocket
const wsManager = new WebSocketManager()
wsManager.connect('vnpy_core', 'ws://localhost:8006/ws')

// 订阅策略更新
wsManager.subscribe('vnpy_core', (data) => {
  if (data.type === 'strategy_update') {
    // 更新策略状态
    updateStrategyState(data)
  }
})
```

## 🎨 UI组件展示

### 策略管理面板
```vue
<template>
  <StrategyManager 
    :strategies="strategies"
    @strategy-start="handleStrategyStart"
    @strategy-stop="handleStrategyStop"
  />
</template>
```

### 实时图表组件
```vue
<template>
  <TradingChart 
    :symbol="'IF2312.CFFEX'"
    :data="klineData"
    :indicators="['MA', 'MACD']"
    height="400px"
  />
</template>
```

## 🖥️ 开发环境配置

### Vite代理配置
```javascript
// vite.config.js
export default defineConfig({
  server: {
    proxy: {
      '/api': {
        target: 'http://localhost:8006',
        changeOrigin: true
      },
      '/ws': {
        target: 'ws://localhost:8006',
        ws: true
      }
    }
  }
})
```

### Element Plus自动导入
```javascript
// vite.config.js  
import AutoImport from 'unplugin-auto-import/vite'
import Components from 'unplugin-vue-components/vite'
import { ElementPlusResolver } from 'unplugin-vue-components/resolvers'

export default defineConfig({
  plugins: [
    AutoImport({
      resolvers: [ElementPlusResolver()]
    }),
    Components({
      resolvers: [ElementPlusResolver()]
    })
  ]
})
```

## 📊 性能优化

### 代码分割
```javascript
// 路由懒加载
const Dashboard = () => import('@/views/Dashboard.vue')
const Strategy = () => import('@/views/Strategy.vue')

// Vendor分离
export default defineConfig({
  build: {
    rollupOptions: {
      output: {
        manualChunks: {
          'vue-vendor': ['vue', 'vue-router', 'pinia'],
          'ui-vendor': ['element-plus'],
          'chart-vendor': ['echarts', 'vue-echarts']
        }
      }
    }
  }
})
```

### 图表性能优化
```javascript
// ECharts数据量大时的优化
const chartOptions = {
  animation: false,  // 禁用动画
  dataZoom: [{       // 启用数据缩放
    type: 'inside'
  }]
}
```

## 🧪 测试和质量

### 代码质量工具
```bash
# ESLint代码检查
npm run lint

# Prettier代码格式化
npm run format

# TypeScript类型检查
npm run type-check
```

### 单元测试
```bash
# 运行测试
npm run test

# 测试覆盖率
npm run test:coverage
```

## 🚀 部署配置

### 开发环境
```bash
npm run dev
# 访问: http://localhost:3000
```

### 生产环境
```bash
# 构建
npm run build

# 部署到nginx
cp -r dist/* /var/www/html/
```

### Docker部署
```dockerfile
FROM node:18-alpine
WORKDIR /app
COPY package*.json ./
RUN npm ci --only=production
COPY . .
RUN npm run build
EXPOSE 3000
CMD ["npm", "run", "preview"]
```

## 🎯 最佳实践

### 组件开发
- 使用Composition API
- 采用TypeScript类型定义
- 遵循Element Plus设计规范

### 状态管理
- 使用Pinia进行状态管理
- 按业务模块划分store
- 合理使用computed和watch

### API调用
- 统一的错误处理机制
- 请求拦截器添加认证
- 响应拦截器处理状态码

## 🤝 贡献指南

1. Fork本仓库
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 遵循代码规范，运行测试
4. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
5. 推送到分支 (`git push origin feature/AmazingFeature`)
6. 创建Pull Request

---

**🎨 VnPy Web Frontend - 让量化交易界面更优雅！**
