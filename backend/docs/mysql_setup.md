# MySQL数据库安装和配置指南

## 1. Windows下MySQL安装

### 方法一：使用MySQL官方安装程序（推荐）

1. **下载MySQL安装程序**
   - 访问 [MySQL官网](https://dev.mysql.com/downloads/installer/)
   - 下载 `mysql-installer-community-8.0.xx.x.msi`

2. **运行安装程序**
   ```
   - 选择 "Developer Default" 或 "Server only"
   - 设置root密码（建议：vnpy123456）
   - 端口使用默认的 3306
   - 配置Windows服务自动启动
   ```

3. **验证安装**
   ```bash
   mysql --version
   mysql -u root -p
   ```

### 方法二：使用Chocolatey包管理器

```powershell
# 安装Chocolatey（如果未安装）
Set-ExecutionPolicy Bypass -Scope Process -Force; [System.Net.ServicePointManager]::SecurityProtocol = [System.Net.ServicePointManager]::SecurityProtocol -bor 3072; iex ((New-Object System.Net.WebClient).DownloadString('https://community.chocolatey.org/install.ps1'))

# 安装MySQL
choco install mysql

# 启动MySQL服务
net start mysql80
```

### 方法三：使用Docker（开发环境推荐）

```bash
# 拉取MySQL镜像
docker pull mysql:8.0

# 运行MySQL容器
docker run --name vnpy-mysql -e MYSQL_ROOT_PASSWORD=vnpy123456 -p 3306:3306 -d mysql:8.0

# 连接到MySQL
docker exec -it vnpy-mysql mysql -u root -p
```

## 2. 创建VnPy数据库和用户

连接到MySQL后，执行以下SQL命令：

```sql
-- 创建数据库
CREATE DATABASE IF NOT EXISTS vnpy_web 
CHARACTER SET utf8mb4 
COLLATE utf8mb4_unicode_ci;

-- 创建用户（可选，使用root也可以）
CREATE USER IF NOT EXISTS 'vnpy_user'@'localhost' IDENTIFIED BY 'vnpy_password';

-- 授权
GRANT ALL PRIVILEGES ON vnpy_web.* TO 'vnpy_user'@'localhost';
FLUSH PRIVILEGES;

-- 查看数据库
SHOW DATABASES;

-- 使用数据库
USE vnpy_web;

-- 查看表（初始为空）
SHOW TABLES;
```

## 3. 配置VnPy后端

1. **复制配置文件**
   ```bash
   cd backend
   cp config.env.example config.env
   ```

2. **编辑配置文件** (`config.env`)
   ```env
   # 数据库配置
   DB_TYPE=mysql
   DB_HOST=localhost
   DB_PORT=3306
   DB_USER=vnpy_user
   DB_PASSWORD=vnpy_password
   DB_NAME=vnpy_web
   
   # 或者使用root用户
   # DB_USER=root
   # DB_PASSWORD=vnpy123456
   ```

## 4. 测试数据库连接

使用Python测试连接：

```python
# test_mysql_connection.py
from backend.src.core.database_config import DatabaseConfig

# 创建MySQL配置
config = DatabaseConfig(
    db_type="mysql",
    host="localhost",
    port=3306,
    username="vnpy_user",  # 或 "root"
    password="vnpy_password",  # 或 "vnpy123456"
    database="vnpy_web"
)

# 测试连接
if config.test_connection():
    print("✅ MySQL连接成功！")
    print(f"连接URL: {config.build_connection_url()}")
else:
    print("❌ MySQL连接失败！")
```

## 5. 常见问题解决

### 问题1：连接被拒绝
```bash
# 检查MySQL服务是否运行
net start mysql80

# 或者
services.msc  # 查找MySQL80服务并启动
```

### 问题2：密码认证失败
```sql
-- 重置root密码
ALTER USER 'root'@'localhost' IDENTIFIED BY 'new_password';
FLUSH PRIVILEGES;
```

### 问题3：字符集问题
```sql
-- 查看字符集
SHOW VARIABLES LIKE 'character_set%';

-- 设置字符集
SET NAMES utf8mb4;
```

### 问题4：端口被占用
```bash
# 查看端口占用
netstat -ano | findstr 3306

# 修改MySQL端口（my.ini文件）
[mysqld]
port=3307
```

## 6. 性能优化配置

编辑MySQL配置文件 `my.ini`（通常在MySQL安装目录）：

```ini
[mysqld]
# 基础配置
port=3306
character-set-server=utf8mb4
collation-server=utf8mb4_unicode_ci

# 性能配置
innodb_buffer_pool_size=256M
innodb_log_file_size=64M
max_connections=100
query_cache_size=32M
query_cache_type=1

# 日志配置
general_log=0
slow_query_log=1
slow_query_log_file=slow.log
long_query_time=2

[mysql]
default-character-set=utf8mb4
```

重启MySQL服务使配置生效：
```bash
net stop mysql80
net start mysql80
```

## 7. 备份和恢复

### 备份数据库
```bash
mysqldump -u root -p vnpy_web > vnpy_web_backup.sql
```

### 恢复数据库
```bash
mysql -u root -p vnpy_web < vnpy_web_backup.sql
```

## 8. 监控和管理工具

推荐使用以下工具管理MySQL：

1. **MySQL Workbench**（官方图形化工具）
2. **phpMyAdmin**（Web界面）
3. **DBeaver**（通用数据库工具）
4. **Navicat**（商业工具）

## 9. 安全建议

1. **修改默认端口**
2. **设置强密码**
3. **限制远程访问**
4. **定期备份数据**
5. **更新MySQL版本**
6. **配置防火墙规则**

## 10. 开发环境快速启动

如果只是开发测试，可以使用以下快速配置：

```bash
# 使用SQLite（无需安装MySQL）
DB_TYPE=sqlite
DB_SQLITE_PATH=./data/vnpy_web.db

# 或者使用Docker MySQL
docker run --name vnpy-mysql -e MYSQL_ROOT_PASSWORD=123456 -p 3306:3306 -d mysql:8.0
```

配置完成后，运行后端服务即可自动创建数据表。
