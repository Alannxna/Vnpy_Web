# VnPy Web 量化交易系统

<div align="center">
  <img src="frontend/public/favicon.svg" alt="VnPy Web Logo" width="80" height="80">
  <h1>VnPy Web 量化交易系统</h1>
  <p>现代化的量化交易系统Web界面</p>
  
  ![License](https://img.shields.io/badge/license-MIT-blue.svg)
  ![Python](https://img.shields.io/badge/python-3.8+-blue.svg)
  ![Vue](https://img.shields.io/badge/vue-3.x-green.svg)
  ![FastAPI](https://img.shields.io/badge/fastapi-0.104+-red.svg)
</div>

## 🚀 项目简介

VnPy Web 是基于 VnPy 量化交易框架开发的现代化Web界面系统，提供完整的量化交易功能，包括策略管理、实时监控、数据分析等。

### ✨ 主要特性

- 🎯 **现代化界面** - 基于 Vue 3 + Element Plus 的响应式设计
- ⚡ **高性能架构** - FastAPI 后端 + 微服务架构
- 📊 **实时监控** - WebSocket 实时数据推送
- 🔒 **安全可靠** - JWT 认证 + RBAC 权限控制
- 🛠️ **易于部署** - Docker 容器化部署
- 📈 **丰富图表** - ECharts 数据可视化

## 🏗️ 系统架构

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Frontend      │    │   Backend       │    │   Database      │
│   (Vue 3)       │◄──►│   (FastAPI)     │◄──►│   (SQLite)      │
│   Port: 3000    │    │   Port: 8006    │    │                 │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

### 🔧 技术栈

**前端技术栈:**
- Vue 3.x - 渐进式JavaScript框架
- Element Plus - Vue 3 UI组件库
- Vite - 现代化构建工具
- Pinia - 状态管理
- Vue Router - 路由管理
- ECharts - 数据可视化
- Axios - HTTP客户端

**后端技术栈:**
- FastAPI - 现代Python Web框架
- SQLAlchemy - ORM数据库工具
- Pydantic - 数据验证
- JWT - 身份认证
- WebSockets - 实时通信
- Uvicorn - ASGI服务器

## 📦 快速开始

### 环境要求

- Python 3.8+
- Node.js 16+
- npm 或 yarn

### 🔧 安装步骤

1. **克隆项目**
   ```bash
   git clone https://github.com/vnpy/vnpy-web.git
   cd vnpy-web
   ```

2. **安装依赖**
   ```bash
   # 使用 Makefile（推荐）
   make install
   
   # 或手动安装
   cd backend && pip install -r requirements.txt
   cd ../frontend && npm install
   ```

3. **配置环境变量**
   ```bash
   # 后端配置
   cp backend/.env.example backend/.env
   
   # 前端配置
   cp frontend/.env.example frontend/.env.development
   ```

4. **初始化数据库**
   ```bash
   cd backend
   python tools/database_init.py
   ```

5. **启动开发环境**
   ```bash
   # 使用 Makefile（推荐）
   make dev
   
   # 或手动启动
   cd backend && python run_services.py &
   cd frontend && npm run dev
   ```

6. **访问应用**
   - 前端界面: http://localhost:3000
   - 后端API: http://localhost:8006
   - API文档: http://localhost:8006/docs

## 📖 使用指南

### 🎮 主要功能

1. **策略管理** - 创建、编辑、部署量化策略
2. **实时监控** - 监控策略运行状态和交易信号
3. **数据分析** - 历史数据分析和回测结果
4. **系统管理** - 用户管理、权限控制、系统配置

### 🔐 用户认证

系统采用JWT认证机制：
- 默认管理员账户: `admin / admin`
- 登录后获取访问令牌
- 令牌自动刷新机制

## 🐳 Docker 部署

### 开发环境

```bash
# 构建并启动所有服务
docker-compose up -d

# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f
```

### 生产环境

```bash
# 使用生产配置
docker-compose -f docker-compose.prod.yml up -d
```

## 🧪 测试

```bash
# 运行所有测试
make test

# 单独运行后端测试
cd backend && python -m pytest

# 单独运行前端测试
cd frontend && npm run test
```

## 📝 开发指南

### 🎨 代码规范

**后端代码规范:**
```bash
# 代码格式化
make format

# 代码检查
make lint
```

**前端代码规范:**
```bash
cd frontend

# 格式化代码
npm run format

# 检查代码
npm run lint
```

### 🔧 项目结构

```
vnpy-web/
├── backend/                 # 后端服务
│   ├── src/                # 源代码
│   │   ├── api/           # API路由
│   │   ├── core/          # 核心配置
│   │   ├── database/      # 数据库
│   │   ├── models/        # 数据模型
│   │   └── services/      # 业务服务
│   ├── tests/             # 测试文件
│   └── requirements.txt   # Python依赖
├── frontend/               # 前端应用
│   ├── src/               # 源代码
│   │   ├── components/    # Vue组件
│   │   ├── views/         # 页面视图
│   │   ├── store/         # 状态管理
│   │   └── api/           # API接口
│   └── package.json       # Node依赖
├── docs/                   # 项目文档
├── docker-compose.yml      # Docker编排
└── Makefile               # 项目管理命令
```

## 🤝 贡献指南

1. Fork 项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 打开 Pull Request

## 📄 许可证

本项目基于 MIT 许可证开源 - 查看 [LICENSE](LICENSE) 文件了解详情。

## 🙏 致谢

- [VnPy](https://github.com/vnpy/vnpy) - 量化交易框架
- [FastAPI](https://fastapi.tiangolo.com/) - 现代Python Web框架
- [Vue.js](https://vuejs.org/) - 渐进式JavaScript框架
- [Element Plus](https://element-plus.org/) - Vue 3 UI组件库

## 📞 联系我们

- 项目主页: https://github.com/vnpy/vnpy-web
- 问题反馈: https://github.com/vnpy/vnpy-web/issues
- 官方文档: https://vnpy.readthedocs.io/

---

<div align="center">
  <p>如果这个项目对您有帮助，请给个 ⭐ Star 支持一下！</p>
</div>