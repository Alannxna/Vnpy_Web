# VnPy Web Backend

VnPy Web后端服务，基于FastAPI构建的现代化量化交易平台后端。

## 🚀 快速开始

### 1. 环境要求

- Python 3.8+
- MySQL 8.0+ / PostgreSQL 12+ / SQLite 3.31+ (可选)
- Redis 6.0+ (可选，用于缓存和会话)

### 2. 安装依赖

```bash
cd backend
pip install -r requirements.txt
```

### 3. 配置数据库

#### 方法一：使用SQLite（推荐开发环境）

```bash
# 复制配置文件
cp config.env.example config.env

# 编辑配置文件，使用SQLite
DB_TYPE=sqlite
DB_SQLITE_PATH=./data/vnpy_web.db
```

#### 方法二：使用MySQL

1. 安装MySQL（参考 [MySQL安装指南](docs/mysql_setup.md)）
2. 配置数据库连接：

```bash
# 编辑配置文件
DB_TYPE=mysql
DB_HOST=localhost
DB_PORT=3306
DB_USER=vnpy_user
DB_PASSWORD=your_password
DB_NAME=vnpy_web
```

### 4. 初始化数据库

```bash
# 初始化数据库和创建管理员用户
python scripts/init_database.py

# 测试数据库连接
python scripts/test_connection.py
```

### 5. 启动服务

```bash
# 开发模式
python main.py

# 或使用uvicorn
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

服务启动后访问：
- API文档：http://localhost:8000/docs
- 健康检查：http://localhost:8000/health

## 📁 项目结构

```
backend/
├── src/                    # 源代码目录
│   ├── api/               # API路由
│   │   ├── auth/          # 认证相关API
│   │   ├── trading/       # 交易相关API
│   │   ├── strategy/      # 策略相关API
│   │   └── portfolio/     # 投资组合API
│   ├── core/              # 核心模块
│   │   ├── app_config.py  # 应用配置
│   │   ├── database_config.py # 数据库配置
│   │   ├── path_config.py # 路径配置
│   │   └── security.py    # 安全相关
│   ├── models/            # 数据模型
│   ├── services/          # 业务逻辑
│   ├── schemas/           # Pydantic模式
│   └── utils/             # 工具函数
├── scripts/               # 脚本文件
│   ├── init_database.py   # 数据库初始化
│   └── test_connection.py # 连接测试
├── docs/                  # 文档
│   └── mysql_setup.md     # MySQL安装指南
├── data/                  # 数据文件（自动创建）
├── logs/                  # 日志文件（自动创建）
├── config.env.example     # 配置文件示例
└── requirements.txt       # Python依赖
```

## ⚙️ 配置说明

### 环境变量配置

主要配置项说明：

```env
# === 应用基础配置 ===
APP_NAME=VnPy Web Backend
DEBUG=false
SECRET_KEY=your-secret-key

# === 服务器配置 ===
HOST=0.0.0.0
PORT=8000

# === 数据库配置 ===
DB_TYPE=mysql                    # sqlite, mysql, postgresql
DB_HOST=localhost
DB_PORT=3306
DB_USER=vnpy_user
DB_PASSWORD=your_password
DB_NAME=vnpy_web

# === 文件存储配置 ===
DATA_DIR=./data
LOG_DIR=./logs
VNPY_DATA_DIR=./vnpy_data

# === 安全配置 ===
JWT_SECRET_KEY=your-jwt-secret
CORS_ORIGINS=["http://localhost:3000"]
```

完整配置项参考 `config.env.example` 文件。

## 🔧 开发工具

### 数据库管理

```bash
# 测试数据库连接
python scripts/test_connection.py

# 初始化数据库
python scripts/init_database.py

# 重置数据库（谨慎使用）
python scripts/reset_database.py
```

### API测试

启动服务后，可以通过以下方式测试API：

1. **Swagger UI**: http://localhost:8000/docs
2. **ReDoc**: http://localhost:8000/redoc
3. **curl命令**:
```bash
# 健康检查
curl http://localhost:8000/health

# 用户注册
curl -X POST "http://localhost:8000/api/v1/auth/register" \
  -H "Content-Type: application/json" \
  -d '{"username":"test","email":"test@example.com","password":"test123"}'
```

## 📊 数据库支持

### SQLite
- **优点**: 零配置，适合开发和小规模部署
- **缺点**: 不支持并发写入，性能有限
- **配置**: `DB_TYPE=sqlite`

### MySQL
- **优点**: 高性能，成熟稳定，支持集群
- **缺点**: 需要额外安装和配置
- **配置**: `DB_TYPE=mysql`

### PostgreSQL
- **优点**: 功能丰富，支持JSON，事务性强
- **缺点**: 相对复杂，资源消耗较大
- **配置**: `DB_TYPE=postgresql`

## 🔐 安全特性

- JWT令牌认证
- 密码哈希存储
- CORS跨域控制
- SQL注入防护
- XSS攻击防护
- 请求限流
- 输入验证

## 📈 性能优化

- 数据库连接池
- 异步I/O支持
- 查询缓存
- 分页查询
- 索引优化
- 静态文件缓存

## 🐳 Docker部署

```bash
# 构建镜像
docker build -t vnpy-web-backend .

# 运行容器
docker run -d \
  --name vnpy-backend \
  -p 8000:8000 \
  -e DB_TYPE=sqlite \
  -v $(pwd)/data:/app/data \
  vnpy-web-backend
```

## 📝 日志管理

日志配置：
```env
LOG_LEVEL=INFO              # DEBUG, INFO, WARNING, ERROR
LOG_FORMAT=json             # json, text
LOG_ROTATION=1 day          # 日志轮转
LOG_RETENTION=30 days       # 日志保留
```

日志文件位置：
- 应用日志：`logs/app.log`
- 访问日志：`logs/access.log`
- 错误日志：`logs/error.log`

## 🧪 测试

```bash
# 运行单元测试
pytest tests/

# 运行集成测试
pytest tests/integration/

# 生成覆盖率报告
pytest --cov=src tests/
```

## 🚀 部署指南

### 开发环境
```bash
python main.py
```

### 生产环境
```bash
# 使用Gunicorn
gunicorn main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000

# 使用Supervisor管理进程
supervisorctl start vnpy-web-backend
```

## 🤝 贡献指南

1. Fork项目
2. 创建特性分支
3. 提交代码
4. 发起Pull Request

## 📄 许可证

MIT License

## 🆘 常见问题

### 1. 数据库连接失败
- 检查数据库服务是否启动
- 验证连接参数是否正确
- 确认防火墙设置

### 2. 端口被占用
```bash
# 查看端口占用
netstat -ano | findstr 8000

# 修改端口
PORT=8001
```

### 3. 依赖安装失败
```bash
# 使用国内镜像
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple/
```

### 4. 权限问题
```bash
# Linux/Mac
chmod +x scripts/*.py

# Windows
# 使用管理员权限运行PowerShell
```

## 📞 联系方式

- 项目地址：https://github.com/vnpy/vnpy
- 文档地址：https://www.vnpy.com
- 社区论坛：https://github.com/vnpy/vnpy/discussions

---

**VnPy Web Backend** - 让量化交易更简单 🚀