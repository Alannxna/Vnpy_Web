# VnPy 服务监控仪表盘

一个独立的服务状态监控面板，无需登录即可访问，实时显示所有微服务状态。

## 🚀 快速启动

### Windows

```bash
# 双击运行
start_dashboard.bat

# 或命令行启动
python start_dashboard.py
```

### Linux/macOS

```bash
# 安装依赖
pip install -r requirements.txt

# 启动服务
python start_dashboard.py
```

## 🌐 访问地址

启动后访问: **http://localhost:8005**

## 📊 功能特点

### 🛠️ 服务监控
- **实时状态检测**: 自动检测所有微服务端口状态
- **健康检查**: 通过HTTP健康端点验证服务状态
- **服务分类**: 按类型分组显示（web/api/service/dashboard）
- **状态标识**: 
  - 🟢 在线 - 端口开放且健康检查通过
  - 🟡 部分 - 端口开放但健康检查失败
  - 🔴 离线 - 端口未开放

### 📈 系统信息
- **CPU使用率**: 实时CPU占用百分比
- **内存使用**: 内存使用量和占用率
- **磁盘空间**: 磁盘使用情况
- **运行时间**: 系统启动时间

### 🔄 自动刷新
- **定时刷新**: 每10秒自动更新数据
- **手动刷新**: 点击按钮立即刷新
- **智能更新**: 页面获得焦点时自动刷新

## 🎨 设计特色

- **暗色主题**: 专业的深色界面设计
- **响应式布局**: 支持桌面和移动设备
- **实时动画**: 流畅的状态变化动画
- **现代UI**: 毛玻璃效果和渐变设计

## 🔧 监控的服务

| 服务名称 | 端口 | 描述 | 类型 |
|---------|------|------|------|
| 前端界面 | 8080 | Vue.js 用户界面 | web |
| API网关 | 8001 | REST API 服务 | api |
| 用户服务 | 8002 | 用户管理和认证 | service |
| 交易服务 | 8003 | 交易执行和管理 | service |
| 监控服务 | 8004 | 系统监控和日志 | service |
| 服务仪表盘 | 8005 | 服务状态监控面板 | dashboard |

## 📝 技术栈

- **后端**: Flask (轻量级Web框架)
- **前端**: 原生HTML/CSS/JavaScript
- **监控**: psutil (系统信息)
- **网络**: requests (HTTP健康检查)

## 🛠️ 开发说明

### 文件结构
```
service_dashboard/
├── app.py                  # Flask应用主文件
├── start_dashboard.py      # 启动脚本
├── start_dashboard.bat     # Windows启动脚本
├── requirements.txt        # Python依赖
├── templates/
│   └── dashboard.html      # 仪表盘HTML模板
├── static/
│   └── favicon.svg         # 网站图标
└── README.md              # 说明文档
```

### API接口

- `GET /` - 仪表盘主页
- `GET /health` - 健康检查端点
- `GET /api/services` - 获取所有服务状态
- `GET /api/system` - 获取系统信息

### 添加新服务

在 `app.py` 中的 `SERVICES` 配置中添加:

```python
'service_id': {
    'name': '服务名称',
    'port': 端口号,
    'description': '服务描述',
    'health_check': 'http://localhost:端口/health',
    'type': '服务类型'
}
```

## 🔒 安全说明

- 该仪表盘设计为内网使用，不包含认证机制
- 建议仅在受信任的网络环境中运行
- 如需公网访问，请添加适当的安全措施

## 📞 支持与反馈

如有问题或建议，请联系开发团队。
