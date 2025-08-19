# VnPy Web 全服务启动脚本使用说明

## 📋 概述

本项目提供了三个启动脚本，可以一键启动所有前后端服务：

- **Python脚本** (`start_all_services.py`) - 跨平台，功能最完整
- **Windows批处理** (`start_all_services.bat`) - Windows用户专用
- **Linux/macOS Shell脚本** (`start_all_services.sh`) - Unix系统用户专用

## 🚀 启动的服务

| 服务名称 | 端口 | 说明 | 必需性 |
|---------|------|------|--------|
| 🌐 前端开发服务器 | 3000 | Vue 3 + Element Plus + TypeScript | ✅ 必需 |
| 🔥 VnPy核心服务 | 8006 | 引擎管理 + 策略管理 + Redis队列 | ✅ 必需 |
| 👤 用户交易服务 | 8001 | 用户认证、账户管理、风险控制 | ⚪ 可选 |
| 📊 策略数据服务 | 8002 | 数据管理、回测分析、技术指标 | ⚪ 可选 |
| 🌐 网关适配服务 | 8004 | CTP接口适配、协议转换 | ⚪ 可选 |
| 📱 监控通知服务 | 8005 | 系统监控、告警通知 | ⚪ 可选 |
| 🖥️ Web控制台 | 8080 | 系统管理界面 | ⚪ 可选 |

## 🛠️ 使用方法

### 方法1: Python脚本（推荐）

#### 前置条件
- Python 3.7+
- 已安装项目依赖包

#### 启动命令
```bash
# 在项目根目录执行
python start_all_services.py
```

#### 特点
- ✅ 跨平台兼容（Windows/Linux/macOS）
- ✅ 进程监控和自动重启
- ✅ 优雅关闭服务
- ✅ 实时状态显示
- ✅ 错误处理和日志

### 方法2: Windows批处理

#### 前置条件
- Windows系统
- Python已添加到PATH
- Node.js已添加到PATH

#### 启动命令
```cmd
# 双击运行或在命令行执行
start_all_services.bat
```

#### 特点
- ✅ Windows原生支持
- ✅ 每个服务独立窗口
- ✅ 自动环境检查
- ✅ 支持Conda环境

### 方法3: Linux/macOS Shell脚本

#### 前置条件
- Linux/macOS系统
- Python 3.7+
- Node.js
- bash shell

#### 启动命令
```bash
# 添加执行权限
chmod +x start_all_services.sh

# 执行脚本
./start_all_services.sh
```

#### 特点
- ✅ Unix系统原生支持
- ✅ 彩色输出
- ✅ 信号处理
- ✅ 进程管理

## 🔧 环境配置

### Python环境
```bash
# 使用conda（推荐）
conda activate vnpy_web

# 或使用系统Python
python --version
```

### Node.js环境
```bash
# 检查版本
node --version
npm --version

# 安装前端依赖
cd frontend
npm install
```

### 数据库配置
确保MySQL环境变量已设置：
```bash
export DB_HOST=localhost
export DB_PORT=3306
export DB_USER=root
export DB_PASSWORD=your_password
export DB_NAME=vnpy_web
```

## 📊 服务状态监控

启动后，脚本会显示：
- 各服务的运行状态
- 进程ID (PID)
- 服务访问地址
- 实时监控信息

## 🛑 停止服务

### Python脚本
- 按 `Ctrl+C` 优雅停止所有服务

### Windows批处理
- 关闭对应的命令行窗口
- 或按 `Ctrl+C` 停止

### Shell脚本
- 按 `Ctrl+C` 优雅停止所有服务

## 🔍 故障排除

### 常见问题

#### 1. 端口被占用
```bash
# 查看端口占用
netstat -ano | findstr :8001  # Windows
lsof -i :8001                 # Linux/macOS
```

#### 2. 服务启动失败
- 检查Python环境：`python --version`
- 检查Node.js环境：`node --version`
- 检查依赖安装：`pip list` / `npm list`
- 查看错误日志

#### 3. 数据库连接失败
- 检查MySQL服务状态
- 验证环境变量设置
- 确认数据库权限

#### 4. 前端无法访问
- 检查端口3000是否被占用
- 确认前端依赖已安装：`npm install`
- 查看浏览器控制台错误

### 日志查看

#### Python脚本
- 启动时会显示详细日志
- 错误信息会高亮显示

#### Windows批处理
- 每个服务窗口显示独立日志
- 关闭窗口查看完整输出

#### Shell脚本
- 彩色日志输出
- 错误和警告高亮显示

## 📁 文件结构

```
vnpy/
├── start_all_services.py      # Python启动脚本
├── start_all_services.bat     # Windows批处理
├── start_all_services.sh      # Linux/macOS脚本
├── README_启动脚本.md         # 本文档
├── frontend/                  # 前端代码
│   ├── package.json
│   └── ...
├── backend/                   # 后端代码
│   ├── requirements.txt
│   ├── run_services.py
│   └── ...
└── ...
```

## 🎯 最佳实践

### 开发环境
1. 使用Python脚本启动，便于调试
2. 保持一个终端窗口监控服务状态
3. 使用 `Ctrl+C` 优雅停止服务

### 生产环境
1. 使用系统服务管理器（systemd/supervisor）
2. 配置日志轮转和监控
3. 设置自动重启策略

### 团队协作
1. 统一使用Python脚本启动
2. 记录环境配置要求
3. 建立故障排除流程

## 📞 技术支持

如遇到问题，请：
1. 查看本文档的故障排除部分
2. 检查服务日志输出
3. 确认环境配置正确
4. 提交Issue并提供详细信息

---

**注意**: 首次使用前，请确保已安装所有必要的依赖包，并正确配置数据库连接。
