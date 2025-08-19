"""
VnPy Web系统配置管理模块 - 兼容性包装器
统一所有配置管理，提供向后兼容的接口
"""

from typing import Optional, List, Dict, Any
import warnings
from pathlib import Path

# 导入新的配置系统
from config.app_config import AppConfig

# 创建全局配置实例
_app_config = AppConfig()


class Settings:
    """配置兼容性包装器类 - 提供向后兼容的接口"""
    
    def __init__(self):
        """初始化配置包装器"""
        self._config = _app_config
        
        # 发出弃用警告
        warnings.warn(
            "直接使用Settings类已弃用，请使用 from .app_config import get_app_config",
            DeprecationWarning,
            stacklevel=2
        )
    
    # === 应用基础配置 ===
    @property
    def app_name(self) -> str:
        return self._config.app_name
    
    @property
    def app_version(self) -> str:
        return self._config.app_version
    
    @property
    def version(self) -> str:
        """向后兼容的版本别名"""
        return self._config.app_version
    
    @property
    def debug(self) -> bool:
        return self._config.debug
    
    @property
    def log_level(self) -> str:
        return self._config.log_level
    
    # === 服务器配置 ===
    @property
    def host(self) -> str:
        return self._config.host
    
    @property
    def port(self) -> int:
        return self._config.port
    
    @property
    def reload(self) -> bool:
        return self._config.reload
    
    # === 安全配置 ===
    @property
    def secret_key(self) -> str:
        return self._config.security.secret_key
    
    @property
    def access_token_expire_minutes(self) -> int:
        return self._config.security.access_token_expire_minutes
    
    @property
    def algorithm(self) -> str:
        return self._config.security.algorithm
    
    # === 交易网关配置 ===
    @property
    def ctp_userid(self) -> str:
        return self._config.trading.ctp_userid
    
    @property
    def ctp_password(self) -> str:
        return self._config.trading.ctp_password
    
    @property
    def ctp_brokerid(self) -> str:
        return self._config.trading.ctp_brokerid
    
    @property
    def ctp_authcode(self) -> str:
        return self._config.trading.ctp_authcode
    
    @property
    def ctp_appid(self) -> str:
        return self._config.trading.ctp_appid
    
    @property
    def ctp_md_address(self) -> str:
        return self._config.trading.ctp_md_address
    
    @property
    def ctp_td_address(self) -> str:
        return self._config.trading.ctp_td_address
    
    # === Redis配置 ===
    @property
    def redis_password(self) -> str:
        return self._config.database.redis_password
    
    @property
    def redis_url(self) -> str:
        return self._config.database.redis_url
    
    # === 文件上传配置 ===
    @property
    def max_upload_size(self) -> int:
        return self._config.files.max_upload_size
    
    # === 日志配置 ===
    @property
    def log_max_size(self) -> int:
        return self._config.logging.max_size
    
    @property
    def log_backup_count(self) -> int:
        return self._config.logging.backup_count
    
    # === VnPy引擎配置 ===
    @property
    def vnpy_log_level(self) -> str:
        return self._config.vnpy.log_level
    
    # === 路径属性 ===
    @property
    def database_url(self) -> str:
        """数据库URL"""
        return self._config.database.database_url
    
    @property
    def vnpy_data_path(self) -> str:
        """VnPy数据路径"""
        return str(self._config.paths.vnpy_data_dir)
    
    @property
    def upload_path(self) -> str:
        """文件上传路径"""
        return str(self._config.paths.upload_dir)
    
    @property
    def log_file_path(self) -> str:
        """日志文件路径"""
        return str(self._config.log_file_path)
    
    @property
    def project_root(self) -> str:
        """项目根目录"""
        return str(self._config.paths.project_root)
    
    @property
    def data_dir(self) -> str:
        """数据目录"""
        return str(self._config.paths.data_dir)
    
    @property
    def logs_dir(self) -> str:
        """日志目录"""
        return str(self._config.paths.logs_dir)
    
    # === 服务配置属性 ===
    @property
    def cors_origins(self) -> str:
        """CORS允许来源"""
        return ",".join(self._config.network.cors_origins)
    
    @property
    def cors_origins_list(self) -> List[str]:
        """获取CORS允许的源列表"""
        return self._config.network.cors_origins
    
    @property
    def ws_heartbeat_interval(self) -> int:
        """WebSocket心跳间隔"""
        return self._config.network.ws_heartbeat_interval
    
    @property
    def service_host(self) -> str:
        """微服务绑定主机"""
        return self._config.host
    
    @property
    def api_host(self) -> str:
        """API对外展示主机"""
        return self._config.host
    
    @property
    def is_development(self) -> bool:
        """判断是否为开发环境"""
        return self._config.debug
    
    @property
    def is_production(self) -> bool:
        """判断是否为生产环境"""
        return not self._config.debug
    
    # === 兼容性方法 ===
    def get_database_config(self, use_test_db: bool = False) -> dict:
        """获取数据库配置"""
        return {
            "url": self._config.database.database_url,
            "echo": self._config.debug,
            "pool_pre_ping": True,
            "pool_recycle": 3600
        }
    
    def get_ctp_config(self) -> dict:
        """获取CTP网关配置"""
        return {
            "用户名": self._config.trading.ctp_userid,
            "密码": self._config.trading.ctp_password,
            "经纪商代码": self._config.trading.ctp_brokerid,
            "授权编码": self._config.trading.ctp_authcode,
            "产品名称": self._config.trading.ctp_appid,
            "行情服务器": self._config.trading.ctp_md_address,
            "交易服务器": self._config.trading.ctp_td_address
        }
    
    def get_service_config(self, service_key: str) -> dict:
        """获取指定微服务配置"""
        services = self._config.services.services
        if service_key in services:
            service = services[service_key]
            return {
                "name": service.name,
                "port": service.port,
                "host": service.host,
                "url": f"http://{service.host}:{service.port}",
                "api_url": f"http://{self._config.host}:{service.port}",
                "description": service.description
            }
        return {}
    
    def get_all_service_configs(self) -> dict:
        """获取所有微服务配置"""
        return {
            key: {
                "name": service.name,
                "port": service.port,
                "host": service.host,
                "url": f"http://{service.host}:{service.port}",
                "api_url": f"http://{self._config.host}:{service.port}",
                "description": service.description
            }
            for key, service in self._config.services.services.items()
        }
    
    def get_service_port(self, service_key: str) -> int:
        """获取服务端口"""
        services = self._config.services.services
        if service_key in services:
            return services[service_key].port
        return 0
    
    # === 新增的访问路径配置的属性 ===
    @property
    def path_config(self):
        """获取路径配置实例 - 兼容性属性"""
        return self._config.paths
    
    @property
    def service_registry(self):
        """获取服务注册表实例 - 兼容性属性"""
        return self._config.services


# 创建全局配置实例（向后兼容）
settings = Settings()


def get_settings() -> Settings:
    """获取配置实例 - 向后兼容函数"""
    warnings.warn(
        "get_settings()已弃用，请使用 from .app_config import get_app_config",
        DeprecationWarning,
        stacklevel=2
    )
    return settings


# === 新的推荐接口 ===
def get_app_config() -> AppConfig:
    """获取应用配置实例 - 推荐使用"""
    return _app_config


# 导出兼容性接口
__all__ = [
    'Settings',
    'settings', 
    'get_settings',
    'get_app_config'
]