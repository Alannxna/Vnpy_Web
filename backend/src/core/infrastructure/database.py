"""
数据库连接和会话管理模块
支持SQLite和PostgreSQL数据库
"""

import asyncio
from typing import AsyncGenerator, Optional
from sqlalchemy import create_engine, MetaData
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from databases import Database
from loguru import logger

from config.app_config import get_app_config

settings = get_app_config()

# === 数据库基础配置 ===
Base = declarative_base()
metadata = MetaData()

# 构建数据库URL
database_url = settings.build_database_url()

# === 同步数据库引擎（用于VnPy兼容）===
if database_url.startswith("sqlite"):
    # SQLite配置
    engine = create_engine(
        database_url,
        connect_args={"check_same_thread": False},  # SQLite特殊配置
        echo=settings.debug
    )
elif database_url.startswith("mysql"):
    # MySQL配置
    engine = create_engine(
        database_url,
        echo=settings.debug,
        pool_pre_ping=True,
        pool_recycle=3600,
        pool_size=settings.db_pool_size,
        max_overflow=settings.db_max_overflow
    )
else:
    # PostgreSQL配置
    engine = create_engine(
        database_url,
        echo=settings.debug,
        pool_pre_ping=True,
        pool_recycle=3600
    )

# 同步会话工厂
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# === 异步数据库引擎（用于FastAPI）===
# 将同步URL转换为异步URL
async_database_url = database_url
if async_database_url.startswith("sqlite:///"):
    async_database_url = async_database_url.replace("sqlite:///", "sqlite+aiosqlite:///")
elif async_database_url.startswith("postgresql://"):
    async_database_url = async_database_url.replace("postgresql://", "postgresql+asyncpg://")
elif async_database_url.startswith("mysql+pymysql://"):
    async_database_url = async_database_url.replace("mysql+pymysql://", "mysql+aiomysql://")

logger.info(f"数据库配置: 同步URL={database_url}")
logger.info(f"数据库配置: 异步URL={async_database_url}")

# 异步引擎
async_engine = create_async_engine(
    async_database_url,
    echo=settings.debug,
    future=True
)

# 异步会话工厂
AsyncSessionLocal = async_sessionmaker(
    async_engine,
    class_=AsyncSession,
    expire_on_commit=False
)

# Databases库实例（用于更简单的异步操作）
database = Database(async_database_url)


class DatabaseManager:
    """数据库管理器"""
    
    def __init__(self):
        self._engine = engine
        self._async_engine = async_engine
        self._database = database
        self._initialized = False
    
    async def initialize(self):
        """初始化数据库连接"""
        try:
            await self._database.connect()
            logger.info("数据库连接初始化成功")
            self._initialized = True
        except Exception as e:
            logger.error(f"数据库连接初始化失败: {e}")
            raise
    
    async def close(self):
        """关闭数据库连接"""
        try:
            if self._database.is_connected:
                await self._database.disconnect()
            logger.info("数据库连接关闭成功")
            self._initialized = False
        except Exception as e:
            logger.error(f"关闭数据库连接失败: {e}")
    
    async def create_tables(self):
        """创建数据表"""
        try:
            async with self._async_engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)
            logger.info("数据表创建成功")
        except Exception as e:
            logger.error(f"创建数据表失败: {e}")
            raise
    
    async def drop_tables(self):
        """删除数据表（谨慎使用）"""
        try:
            async with self._async_engine.begin() as conn:
                await conn.run_sync(Base.metadata.drop_all)
            logger.info("数据表删除成功")
        except Exception as e:
            logger.error(f"删除数据表失败: {e}")
            raise
    
    def get_sync_session(self) -> Session:
        """获取同步数据库会话"""
        return SessionLocal()
    
    async def get_async_session(self) -> AsyncSession:
        """获取异步数据库会话"""
        async with AsyncSessionLocal() as session:
            return session
    
    @property
    def is_connected(self) -> bool:
        """检查是否已连接"""
        return self._database.is_connected
    
    @property
    def is_initialized(self) -> bool:
        """检查是否已初始化"""
        return self._initialized


# 全局数据库管理器实例
db_manager = DatabaseManager()


# === 同步数据库管理器（用于测试） ===
class SyncDatabaseManager:
    """同步数据库管理器"""
    
    def __init__(self):
        self.engine = engine
        self.SessionLocal = SessionLocal
        
    def get_session(self) -> Session:
        """获取数据库会话"""
        return SessionLocal()
    
    def init_database(self):
        """同步初始化数据库"""
        try:
            logger.info("开始同步初始化数据库...")
            # 创建数据表
            Base.metadata.create_all(bind=engine)
            logger.info("同步数据库初始化完成")
        except Exception as e:
            logger.error(f"同步数据库初始化失败: {e}")
            raise
    
    def close(self):
        """关闭数据库连接"""
        try:
            engine.dispose()
            logger.info("数据库连接已关闭")
        except Exception as e:
            logger.error(f"关闭数据库失败: {e}")


# 同步数据库管理器实例
sync_db_manager = SyncDatabaseManager()


# === FastAPI依赖注入函数 ===

def get_sync_db() -> Session:
    """获取同步数据库会话（依赖注入）"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


async def get_async_db() -> AsyncGenerator[AsyncSession, None]:
    """获取异步数据库会话（依赖注入）"""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def get_database() -> Database:
    """获取databases实例（依赖注入）"""
    return database


def get_sync_database() -> SyncDatabaseManager:
    """获取同步数据库管理器（用于测试）"""
    return sync_db_manager


# === 数据库操作辅助函数 ===

async def execute_query(query: str, values: dict = None) -> list:
    """执行查询"""
    try:
        if values:
            result = await database.fetch_all(query, values=values)
        else:
            result = await database.fetch_all(query)
        return result
    except Exception as e:
        logger.error(f"执行查询失败: {e}")
        raise


async def execute_one(query: str, values: dict = None) -> Optional[dict]:
    """执行查询并返回单条记录"""
    try:
        if values:
            result = await database.fetch_one(query, values=values)
        else:
            result = await database.fetch_one(query)
        return result
    except Exception as e:
        logger.error(f"执行单条查询失败: {e}")
        raise


async def execute_command(query: str, values: dict = None) -> int:
    """执行命令（INSERT/UPDATE/DELETE）"""
    try:
        if values:
            result = await database.execute(query, values=values)
        else:
            result = await database.execute(query)
        return result
    except Exception as e:
        logger.error(f"执行命令失败: {e}")
        raise


# === 健康检查函数 ===

async def check_database_health() -> bool:
    """检查数据库连接健康状态"""
    try:
        await database.fetch_one("SELECT 1")
        return True
    except Exception as e:
        logger.error(f"数据库健康检查失败: {e}")
        return False


# === 数据库初始化函数 ===

async def init_database():
    """初始化数据库"""
    try:
        logger.info("开始初始化数据库...")
        
        # 连接数据库
        await db_manager.initialize()
        
        # 创建数据表
        await db_manager.create_tables()
        
        # 检查连接
        is_healthy = await check_database_health()
        if not is_healthy:
            raise Exception("数据库健康检查失败")
        
        logger.info("数据库初始化完成")
        
    except Exception as e:
        logger.error(f"数据库初始化失败: {e}")
        raise


async def close_database():
    """关闭数据库连接"""
    try:
        await db_manager.close()
        logger.info("数据库连接已关闭")
    except Exception as e:
        logger.error(f"关闭数据库失败: {e}") 
