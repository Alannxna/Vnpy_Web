#!/usr/bin/env python3
"""
数据库初始化脚本
用于创建数据库、表和初始数据
"""

import sys
import os
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.core.database_config import DatabaseConfig, get_database_config, get_database_manager
from src.core.app_config import get_app_config, get_database_config_dict
from sqlalchemy import text
from loguru import logger
import asyncio


def create_mysql_database_and_user():
    """创建MySQL数据库和用户"""
    config = get_app_config()
    
    if config.db_type.lower() != 'mysql':
        logger.info("当前不是MySQL数据库，跳过数据库和用户创建")
        return True
    
    try:
        # 连接到MySQL服务器（不指定数据库）
        root_config = DatabaseConfig(
            db_type="mysql",
            host=config.db_host,
            port=config.db_port or 3306,
            username="root",  # 假设使用root连接
            password=input("请输入MySQL root密码: "),
            database="mysql"  # 连接到系统数据库
        )
        
        logger.info("连接到MySQL服务器...")
        if not root_config.test_connection():
            logger.error("无法连接到MySQL服务器")
            return False
        
        # 创建数据库管理器
        from src.core.database_config import DatabaseManager
        manager = DatabaseManager(root_config)
        
        with manager.engine.connect() as conn:
            # 创建数据库
            database_name = config.db_name
            logger.info(f"创建数据库: {database_name}")
            conn.execute(text(f"""
                CREATE DATABASE IF NOT EXISTS `{database_name}` 
                CHARACTER SET utf8mb4 
                COLLATE utf8mb4_unicode_ci
            """))
            
            # 创建用户（如果不是root）
            if config.db_user and config.db_user != 'root':
                user_name = config.db_user
                password = config.db_password
                
                logger.info(f"创建用户: {user_name}")
                
                # 删除用户（如果存在）
                conn.execute(text(f"DROP USER IF EXISTS '{user_name}'@'localhost'"))
                
                # 创建用户
                conn.execute(text(f"CREATE USER '{user_name}'@'localhost' IDENTIFIED BY '{password}'"))
                
                # 授权
                conn.execute(text(f"GRANT ALL PRIVILEGES ON `{database_name}`.* TO '{user_name}'@'localhost'"))
                conn.execute(text("FLUSH PRIVILEGES"))
                
                logger.info(f"用户 {user_name} 创建成功并已授权")
        
        manager.close()
        logger.info("MySQL数据库和用户创建完成")
        return True
        
    except Exception as e:
        logger.error(f"创建MySQL数据库和用户失败: {e}")
        return False


def test_database_connection():
    """测试数据库连接"""
    logger.info("测试数据库连接...")
    
    try:
        config_dict = get_database_config_dict()
        db_config = DatabaseConfig(**config_dict)
        
        if db_config.test_connection():
            logger.info("✅ 数据库连接成功!")
            logger.info(f"数据库类型: {db_config.db_type}")
            logger.info(f"连接URL: {db_config.build_connection_url()}")
            return True
        else:
            logger.error("❌ 数据库连接失败!")
            return False
            
    except Exception as e:
        logger.error(f"数据库连接测试失败: {e}")
        return False


def create_tables():
    """创建数据表"""
    logger.info("创建数据表...")
    
    try:
        # 导入所有Web模型 - 使用正确的模型文件
        from src.models.web_models import (
            WebUser, WebUserSession, WebTradingAccount, WebAccountBalance,
            WebStrategy, WebStrategyLog, WebStrategyParameter, WebOrder, WebTrade, WebPosition,
            WebNotification, WebSystemLog, VnPyDataQuery
        )
        from src.database.database import Base
        
        # 获取数据库管理器
        manager = get_database_manager()
        
        # 创建表
        manager.create_tables(Base)
        
        logger.info("✅ 数据表创建完成!")
        logger.info("已创建的表包括:")
        logger.info("- web_users (用户表)")
        logger.info("- web_user_sessions (用户会话表)")
        logger.info("- web_trading_accounts (交易账户表)")
        logger.info("- web_account_balances (账户资金记录表)")
        logger.info("- web_strategies (策略表)")
        logger.info("- web_strategy_logs (策略日志表)")
        logger.info("- web_strategy_parameters (策略参数表)")
        logger.info("- web_orders (订单表)")
        logger.info("- web_trades (成交记录表)")
        logger.info("- web_positions (持仓表)")
        logger.info("- web_notifications (通知表)")
        logger.info("- web_system_logs (系统日志表)")
        return True
        
    except Exception as e:
        logger.error(f"创建数据表失败: {e}")
        import traceback
        logger.error(f"详细错误信息: {traceback.format_exc()}")
        return False


def create_initial_data():
    """创建初始数据"""
    logger.info("创建初始数据...")
    
    try:
        from src.models.user import User
        from src.domain.user.user_trading_service import UserTradingService
        from src.core.security import get_password_hash
        
        # 获取数据库管理器
        manager = get_database_manager()
        session_factory = manager.get_session_factory()
        
        with session_factory() as session:
            # 检查是否已有管理员用户
            admin_user = session.query(User).filter(User.username == "admin").first()
            
            if not admin_user:
                # 创建管理员用户
                admin_password = input("请设置管理员密码（默认：admin123）: ") or "admin123"
                
                admin_user = User(
                    username="admin",
                    email="admin@vnpy.com",
                    hashed_password=get_password_hash(admin_password),
                    is_active=True,
                    is_superuser=True,
                    full_name="系统管理员"
                )
                
                session.add(admin_user)
                session.commit()
                
                logger.info("✅ 管理员用户创建完成!")
                logger.info(f"用户名: admin")
                logger.info(f"密码: {admin_password}")
            else:
                logger.info("管理员用户已存在，跳过创建")
        
        return True
        
    except Exception as e:
        logger.error(f"创建初始数据失败: {e}")
        return False


def show_config_info():
    """显示配置信息"""
    logger.info("=== 当前配置信息 ===")
    
    config = get_app_config()
    
    logger.info(f"应用名称: {config.app_name}")
    logger.info(f"应用版本: {config.app_version}")
    logger.info(f"调试模式: {config.debug}")
    logger.info(f"服务器地址: {config.host}:{config.port}")
    
    logger.info(f"数据库类型: {config.db_type}")
    if config.db_type.lower() == 'sqlite':
        logger.info(f"SQLite路径: {config.db_sqlite_path or './data/vnpy_web.db'}")
    else:
        logger.info(f"数据库主机: {config.db_host}:{config.db_port}")
        logger.info(f"数据库名称: {config.db_name}")
        logger.info(f"数据库用户: {config.db_user}")
    
    logger.info(f"数据目录: {config.data_dir}")
    logger.info(f"日志目录: {config.log_dir}")
    logger.info("==================")


def main():
    """主函数"""
    logger.info("开始初始化VnPy Web数据库...")
    
    # 显示配置信息
    show_config_info()
    
    # 如果是MySQL，先创建数据库和用户
    if get_app_config().db_type.lower() == 'mysql':
        if not create_mysql_database_and_user():
            logger.error("MySQL数据库和用户创建失败，请检查配置")
            return False
    
    # 测试数据库连接
    if not test_database_connection():
        logger.error("数据库连接失败，请检查配置")
        return False
    
    # 创建数据表
    if not create_tables():
        logger.error("数据表创建失败")
        return False
    
    # 创建初始数据
    if not create_initial_data():
        logger.error("初始数据创建失败")
        return False
    
    logger.info("🎉 数据库初始化完成!")
    logger.info("现在可以启动VnPy Web服务了")
    
    return True


if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        logger.info("用户取消操作")
        sys.exit(1)
    except Exception as e:
        logger.error(f"初始化过程中发生错误: {e}")
        sys.exit(1)
