"""
用户数据库服务
处理用户相关的数据库操作
"""

import json
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from sqlalchemy import and_, or_

from src.models.web_models import WebUser, WebUserSession, WebTradingAccount
from src.database.database import get_sync_db, SessionLocal
from src.core.logging import get_logger

logger = get_logger("user_database_service")


class UserDatabaseService:
    """用户数据库服务"""
    
    def __init__(self):
        self.logger = logger
    
    def get_db_session(self) -> Session:
        """获取数据库会话"""
        return SessionLocal()
    
    # === 用户操作 ===
    
    def create_user(self, user_data: Dict[str, Any]) -> Optional[WebUser]:
        """创建新用户"""
        db = self.get_db_session()
        try:
            # 检查用户名和邮箱是否已存在
            existing_user = db.query(WebUser).filter(
                or_(WebUser.username == user_data["username"], 
                    WebUser.email == user_data["email"])
            ).first()
            
            if existing_user:
                if existing_user.username == user_data["username"]:
                    raise ValueError("用户名已存在")
                if existing_user.email == user_data["email"]:
                    raise ValueError("邮箱已存在")
            
            # 创建新用户（对齐 web_users 表结构）
            user = WebUser(
                user_id=WebUser.generate_user_id(),
                username=user_data["username"],
                email=user_data["email"],
                phone=user_data.get("phone"),
                role=user_data.get("role", "trader"),
                is_active=True,
                is_verified=False
            )
            
            # 设置密码
            user.set_password(user_data["password"])
            
            # 保存到数据库
            db.add(user)
            db.commit()
            db.refresh(user)
            
            self.logger.info(f"用户创建成功: {user.username} (ID: {user.user_id})")
            
            # 创建默认交易账户
            self._create_default_trading_account(db, user.user_id)
            
            # 创建默认风险配置（暂时注释，因为web_models中没有对应的表）
            # self._create_default_risk_config(db, user.user_id)
            
            # 在关闭会话前，从对象中提取数据
            user_data = {
                'user_id': user.user_id,
                'username': user.username,
                'email': user.email,
                'role': user.role,
                'created_at': user.created_at,
                'last_login': user.last_login,
                'is_active': user.is_active,
                'max_order_value': getattr(user, 'max_order_value', 100000.0)
            }
            
            return user_data
            
        except IntegrityError as e:
            db.rollback()
            self.logger.error(f"用户创建失败 - 数据库约束错误: {e}")
            raise ValueError("用户名或邮箱已存在")
        except Exception as e:
            db.rollback()
            self.logger.error(f"用户创建失败: {e}")
            raise
        finally:
            db.close()
    
    def get_user_by_username(self, username: str) -> Optional[WebUser]:
        """根据用户名获取用户"""
        db = self.get_db_session()
        try:
            # 使用 WebUser 模型查询 web_users 表
            user = db.query(WebUser).filter(WebUser.username == username).first()
            return user
        finally:
            db.close()
    
    def get_user_by_email(self, email: str) -> Optional[WebUser]:
        """根据邮箱获取用户"""
        db = self.get_db_session()
        try:
            # 使用 WebUser 模型查询 web_users 表
            user = db.query(WebUser).filter(WebUser.email == email).first()
            return user
        finally:
            db.close()
    
    def get_user_by_id(self, user_id: str) -> Optional[WebUser]:
        """根据用户ID获取用户"""
        db = self.get_db_session()
        try:
            # 使用 WebUser 模型查询 web_users 表
            user = db.query(WebUser).filter(WebUser.user_id == user_id).first()
            return user
        finally:
            db.close()
    
    def check_user_exists(self, username: str, email: str) -> bool:
        """检查用户名或邮箱是否已存在"""
        db = self.get_db_session()
        try:
            # 使用 WebUser 模型查询 web_users 表
            user = db.query(WebUser).filter(
                or_(WebUser.username == username, WebUser.email == email)
            ).first()
            return user is not None
        finally:
            db.close()
    
    def update_user_login_time(self, user_id: str) -> bool:
        """更新用户最后登录时间"""
        db = self.get_db_session()
        try:
            # 使用 WebUser 模型查询 web_users 表
            user = db.query(WebUser).filter(WebUser.user_id == user_id).first()
            if user:
                user.last_login = datetime.utcnow()
                db.commit()
                return True
            return False
        except Exception as e:
            db.rollback()
            self.logger.error(f"更新用户登录时间失败: {e}")
            return False
        finally:
            db.close()
    
    def authenticate_user(self, username: str, password: str) -> Optional[WebUser]:
        """用户认证"""
        user = self.get_user_by_username(username)
        if user and user.is_active and user.verify_password(password):
            # 更新最后登录时间
            self.update_user_login_time(user.user_id)
            return user
        return None
    
    # === 会话操作 ===
    
    def create_user_session(self, user_id: str, user_agent: str = None, ip_address: str = None) -> WebUserSession:
        """创建用户会话"""
        db = self.get_db_session()
        try:
            session = WebUserSession(
                session_id=WebUserSession.generate_session_id(),
                user_id=user_id,
                user_agent=user_agent,
                ip_address=ip_address,
                expires_at=datetime.utcnow() + timedelta(days=7)  # 7天过期
            )
            
            db.add(session)
            db.commit()
            db.refresh(session)
            
            self.logger.info(f"用户会话创建成功: {session.session_id} for user {user_id}")
            return session
            
        except Exception as e:
            db.rollback()
            self.logger.error(f"创建用户会话失败: {e}")
            raise
        finally:
            db.close()
    
    def get_user_session(self, session_id: str) -> Optional[WebUserSession]:
        """获取用户会话"""
        db = self.get_db_session()
        try:
            session = db.query(WebUserSession).filter(
                and_(WebUserSession.session_id == session_id, 
                     WebUserSession.is_active == True)
            ).first()
            return session
        finally:
            db.close()
    
    def invalidate_user_session(self, session_id: str) -> bool:
        """使会话失效"""
        db = self.get_db_session()
        try:
            session = db.query(WebUserSession).filter(WebUserSession.session_id == session_id).first()
            if session:
                session.is_active = False
                db.commit()
                return True
            return False
        except Exception as e:
            db.rollback()
            self.logger.error(f"使会话失效失败: {e}")
            return False
        finally:
            db.close()
    
    def get_active_sessions(self, user_id: str = None) -> List[WebUserSession]:
        """获取活跃会话"""
        db = self.get_db_session()
        try:
            query = db.query(WebUserSession).filter(WebUserSession.is_active == True)
            if user_id:
                query = query.filter(WebUserSession.user_id == user_id)
            
            sessions = query.all()
            return sessions
        finally:
            db.close()
    
    # === 交易账户操作 ===
    
    def _create_default_trading_account(self, db: Session, user_id: str) -> WebTradingAccount:
        """创建默认交易账户（对齐 web_trading_accounts 表结构）"""
        try:
            account = WebTradingAccount(
                account_id=WebTradingAccount.generate_account_id(),
                user_id=user_id,
                account_name="默认账户",
                account_type="demo",
                gateway="SIMULATION",
                initial_capital=10000.0,
                available_cash=10000.0,
                frozen_cash=0.0,
                total_value=10000.0,
                position_value=0.0,
                is_active=True,
                is_connected=False,
            )

            db.add(account)
            db.commit()
            db.refresh(account)

            self.logger.info(f"默认交易账户创建成功: {account.account_id} for user {user_id}")
            return account

        except Exception as e:
            self.logger.error(f"创建默认交易账户失败: {e}")
            raise
    
    def get_user_accounts(self, user_id: str) -> List[WebTradingAccount]:
        """获取用户交易账户"""
        db = self.get_db_session()
        try:
            accounts = db.query(WebTradingAccount).filter(
                and_(WebTradingAccount.user_id == user_id,
                     WebTradingAccount.is_active == True)
            ).all()
            return accounts
        finally:
            db.close()
    
    # === 风险配置操作 ===
    
    # 暂时注释掉风险配置相关代码，因为web_models中没有对应的表
    # def _create_default_risk_config(self, db: Session, user_id: str) -> WebRiskConfig:
    #     """创建默认风险配置"""
    #     try:
    #         # 默认允许的合约
    #         default_symbols = ["SHFE.rb2501", "DCE.i2501", "CZCE.MA501"]
    #         
    #         risk_config = WebRiskConfig(
    #             user_id=user_id,
    #             max_position_value=25000.0,
    #             max_daily_loss=2000.0,
    #             max_single_order=5000.0,
    #             allowed_symbols=json.dumps(default_symbols)
    #         )
    #         
    #         db.add(risk_config)
    #         db.commit()
    #         db.refresh(risk_config)
    #         
    #         self.logger.info(f"默认风险配置创建成功 for user {user_id}")
    #         return risk_config
    #         
    #     except Exception as e:
    #         self.logger.error(f"创建默认风险配置失败: {e}")
    #         raise
    
    # def get_user_risk_config(self, user_id: str) -> Optional[WebRiskConfig]:
    #     """获取用户风险配置"""
    #     db = self.get_db_session()
    #         for user_id in user_id:
    #             return config
    #         finally:
    #             db.close()
    
    # === 统计信息 ===
    
    def get_user_statistics(self) -> Dict[str, Any]:
        """获取用户统计信息"""
        db = self.get_db_session()
        try:
            # 使用 WebUser 模型查询 web_users 表
            total_users = db.query(WebUser).count()
            active_users = db.query(WebUser).filter(WebUser.is_active == True).count()
            verified_users = db.query(WebUser).filter(WebUser.is_verified == True).count()
            
            # 今天注册的用户
            today = datetime.utcnow().date()
            today_users = db.query(WebUser).filter(
                WebUser.created_at >= today
            ).count()
            
            # 活跃会话数
            active_sessions = db.query(WebUserSession).filter(
                WebUserSession.is_active == True
            ).count()
            
            return {
                "total_users": total_users,
                "active_users": active_users,
                "verified_users": verified_users,
                "today_registrations": today_users,
                "active_sessions": active_sessions
            }
        finally:
            db.close()


# 全局用户数据库服务实例
user_db_service = UserDatabaseService()
