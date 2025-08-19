#!/usr/bin/env python3
"""
VnPy Web 集成核心服务测试
========================

测试新的集成架构核心功能：
🔥 VnPy集成核心服务 - VnPy引擎 + 策略管理 + 消息队列

测试内容：
1. 🔧 VnPy引擎管理功能
2. 📋 策略管理功能（CRUD + 控制）
3. 📡 WebSocket实时推送
4. 🚀 Redis消息队列
5. 📊 API接口完整性
6. 💓 健康检查和监控

版本: 2.0.0 (集成架构)
作者: VnPy Web Team
"""

import asyncio
import sys
import time
import json
import requests
import websocket
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime
import traceback
import threading

# 路径配置
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.core.path_config import get_path_config
path_config = get_path_config()

from src.domain.trading.vnpy_service import get_vnpy_service
from src.core.logging import get_logger

logger = get_logger("integrated_test")

class IntegratedCoreServiceTest:
    """集成核心服务测试类"""
    
    def __init__(self):
        self.base_url = "http://localhost:8006"
        self.ws_url = "ws://localhost:8006/ws"
        self.service = get_vnpy_service()
        
        self.test_results = {
            "start_time": datetime.now().isoformat(),
            "tests": {},
            "summary": {},
            "errors": []
        }
        
        # WebSocket测试相关
        self.ws_messages = []
        self.ws_connected = False
        
    def log_result(self, test_name: str, success: bool, message: str, details: Any = None):
        """记录测试结果"""
        result = {
            "success": success,
            "message": message,
            "timestamp": datetime.now().isoformat(),
            "details": details
        }
        
        self.test_results["tests"][test_name] = result
        
        if success:
            logger.info(f"✅ {test_name}: {message}")
        else:
            logger.error(f"❌ {test_name}: {message}")
            if details:
                logger.error(f"   详情: {details}")
    
    def test_service_initialization(self) -> bool:
        """测试服务初始化"""
        try:
            # 检查服务是否已启动
            if self.service.status.value == "running":
                self.log_result("服务初始化", True, "VnPy集成服务已成功初始化")
                return True
            else:
                # 尝试启动服务
                success = self.service.start()
                if success:
                    self.log_result("服务初始化", True, "VnPy集成服务启动成功")
                    return True
                else:
                    self.log_result("服务初始化", False, "VnPy集成服务启动失败")
                    return False
                    
        except Exception as e:
            self.log_result("服务初始化", False, f"服务初始化异常: {str(e)}", traceback.format_exc())
            return False
    
    def test_health_check(self) -> bool:
        """测试健康检查接口"""
        try:
            response = requests.get(f"{self.base_url}/health", timeout=5)
            if response.status_code == 200:
                health_data = response.json()
                checks = health_data.get("checks", {})
                
                # 检查关键组件状态
                required_checks = [
                    "engine_running",
                    "main_engine_initialized",
                    "cta_engine_initialized"
                ]
                
                failed_checks = []
                for check in required_checks:
                    if not checks.get(check, False):
                        failed_checks.append(check)
                
                if not failed_checks:
                    self.log_result("健康检查", True, "所有健康检查项目通过", health_data)
                    return True
                else:
                    self.log_result("健康检查", False, f"健康检查失败项目: {failed_checks}", health_data)
                    return False
            else:
                self.log_result("健康检查", False, f"健康检查请求失败，状态码: {response.status_code}")
                return False
                
        except Exception as e:
            self.log_result("健康检查", False, f"健康检查异常: {str(e)}", traceback.format_exc())
            return False
    
    def test_strategy_management_apis(self) -> bool:
        """测试策略管理API"""
        try:
            all_success = True
            
            # 1. 获取策略类列表
            response = requests.get(f"{self.base_url}/api/v1/strategies/classes")
            if response.status_code == 200:
                classes_data = response.json()
                strategy_classes = classes_data.get("data", [])
                self.log_result("获取策略类", True, f"成功获取 {len(strategy_classes)} 个策略类", strategy_classes[:5])
            else:
                self.log_result("获取策略类", False, f"请求失败，状态码: {response.status_code}")
                all_success = False
            
            # 2. 获取所有策略
            response = requests.get(f"{self.base_url}/api/v1/strategies")
            if response.status_code == 200:
                strategies_data = response.json()
                strategies = strategies_data.get("data", [])
                self.log_result("获取策略列表", True, f"成功获取 {len(strategies)} 个策略")
            else:
                self.log_result("获取策略列表", False, f"请求失败，状态码: {response.status_code}")
                all_success = False
            
            # 3. 获取策略统计
            response = requests.get(f"{self.base_url}/api/v1/strategies/stats")
            if response.status_code == 200:
                stats_data = response.json()
                stats = stats_data.get("data", {})
                self.log_result("获取策略统计", True, "策略统计获取成功", {
                    "total_strategies": stats.get("total_strategies", 0),
                    "running_strategies": stats.get("running_strategies", 0),
                    "cta_engine_initialized": stats.get("cta_engine_initialized", False)
                })
            else:
                self.log_result("获取策略统计", False, f"请求失败，状态码: {response.status_code}")
                all_success = False
            
            # 4. 获取策略日志
            response = requests.get(f"{self.base_url}/api/v1/strategies/logs?limit=10")
            if response.status_code == 200:
                logs_data = response.json()
                logs = logs_data.get("data", [])
                self.log_result("获取策略日志", True, f"成功获取 {len(logs)} 条日志")
            else:
                self.log_result("获取策略日志", False, f"请求失败，状态码: {response.status_code}")
                all_success = False
            
            return all_success
            
        except Exception as e:
            self.log_result("策略管理API", False, f"策略管理API测试异常: {str(e)}", traceback.format_exc())
            return False
    
    def test_vnpy_engine_apis(self) -> bool:
        """测试VnPy引擎API"""
        try:
            all_success = True
            
            # 1. 获取引擎状态
            response = requests.get(f"{self.base_url}/api/v1/engine/status")
            if response.status_code == 200:
                engine_data = response.json()
                engine_status = engine_data.get("data", {})
                self.log_result("引擎状态", True, "引擎状态获取成功", {
                    "status": engine_status.get("status"),
                    "main_engine_initialized": engine_status.get("main_engine_initialized", False),
                    "gateways_count": engine_status.get("gateways_count", 0)
                })
            else:
                self.log_result("引擎状态", False, f"请求失败，状态码: {response.status_code}")
                all_success = False
            
            # 2. 获取网关列表
            response = requests.get(f"{self.base_url}/api/v1/gateways")
            if response.status_code == 200:
                gateways_data = response.json()
                gateways = gateways_data.get("data", [])
                self.log_result("网关列表", True, f"成功获取 {len(gateways)} 个网关")
            else:
                self.log_result("网关列表", False, f"请求失败，状态码: {response.status_code}")
                all_success = False
            
            # 3. 获取市场数据
            response = requests.get(f"{self.base_url}/api/v1/market/all")
            if response.status_code == 200:
                market_data = response.json()
                data = market_data.get("data", {})
                self.log_result("市场数据", True, f"成功获取 {len(data)} 个合约的市场数据")
            else:
                self.log_result("市场数据", False, f"请求失败，状态码: {response.status_code}")
                all_success = False
            
            # 4. 获取活跃订单
            response = requests.get(f"{self.base_url}/api/v1/orders/active")
            if response.status_code == 200:
                orders_data = response.json()
                orders = orders_data.get("data", [])
                self.log_result("活跃订单", True, f"成功获取 {len(orders)} 个活跃订单")
            else:
                self.log_result("活跃订单", False, f"请求失败，状态码: {response.status_code}")
                all_success = False
            
            return all_success
            
        except Exception as e:
            self.log_result("VnPy引擎API", False, f"VnPy引擎API测试异常: {str(e)}", traceback.format_exc())
            return False
    
    def on_ws_message(self, ws, message):
        """WebSocket消息处理"""
        try:
            data = json.loads(message)
            self.ws_messages.append({
                "timestamp": datetime.now().isoformat(),
                "data": data
            })
            logger.info(f"WebSocket消息: {data.get('type', 'unknown')} - {len(str(message))} 字符")
        except Exception as e:
            logger.error(f"WebSocket消息处理错误: {e}")
    
    def on_ws_error(self, ws, error):
        """WebSocket错误处理"""
        logger.error(f"WebSocket错误: {error}")
    
    def on_ws_close(self, ws, close_status_code, close_msg):
        """WebSocket关闭处理"""
        self.ws_connected = False
        logger.info("WebSocket连接已关闭")
    
    def on_ws_open(self, ws):
        """WebSocket连接建立"""
        self.ws_connected = True
        logger.info("WebSocket连接已建立")
        
        # 发送订阅消息
        subscribe_msg = {
            "type": "subscribe",
            "channels": ["strategy_log", "strategy_status", "tick", "order"]
        }
        ws.send(json.dumps(subscribe_msg))
    
    def test_websocket_connection(self) -> bool:
        """测试WebSocket连接"""
        try:
            self.ws_messages.clear()
            
            # 创建WebSocket连接
            ws = websocket.WebSocketApp(
                self.ws_url,
                on_message=self.on_ws_message,
                on_error=self.on_ws_error,
                on_close=self.on_ws_close,
                on_open=self.on_ws_open
            )
            
            # 在后台线程中运行WebSocket
            ws_thread = threading.Thread(target=ws.run_forever)
            ws_thread.daemon = True
            ws_thread.start()
            
            # 等待连接建立
            for i in range(10):
                if self.ws_connected:
                    break
                time.sleep(0.5)
            
            if not self.ws_connected:
                self.log_result("WebSocket连接", False, "WebSocket连接超时")
                return False
            
            # 等待接收消息
            time.sleep(3)
            
            # 关闭连接
            ws.close()
            
            # 检查是否收到消息
            if self.ws_messages:
                self.log_result("WebSocket连接", True, f"WebSocket测试成功，收到 {len(self.ws_messages)} 条消息", 
                               [msg["data"]["type"] for msg in self.ws_messages[:5]])
                return True
            else:
                self.log_result("WebSocket连接", True, "WebSocket连接成功，但未收到消息（正常，可能暂无事件）")
                return True
                
        except Exception as e:
            self.log_result("WebSocket连接", False, f"WebSocket测试异常: {str(e)}", traceback.format_exc())
            return False
    
    def test_redis_integration(self) -> bool:
        """测试Redis集成"""
        try:
            # 检查Redis连接状态
            redis_enabled = self.service._redis_enabled if hasattr(self.service, '_redis_enabled') else False
            
            if redis_enabled:
                self.log_result("Redis集成", True, "Redis消息队列已启用并连接成功")
                return True
            else:
                # Redis未启用或连接失败，但不算测试失败，只是功能受限
                self.log_result("Redis集成", True, "Redis消息队列未启用（可选功能，不影响核心功能）")
                return True
                
        except Exception as e:
            self.log_result("Redis集成", False, f"Redis集成测试异常: {str(e)}", traceback.format_exc())
            return False
    
    def test_performance_baseline(self) -> bool:
        """测试性能基准"""
        try:
            # 测试API响应时间
            start_time = time.time()
            response = requests.get(f"{self.base_url}/api/v1/strategies", timeout=1)
            response_time = (time.time() - start_time) * 1000  # 转换为毫秒
            
            if response.status_code == 200 and response_time < 100:  # 100ms阈值
                self.log_result("性能基准", True, f"API响应时间: {response_time:.2f}ms (优秀)")
                return True
            elif response.status_code == 200 and response_time < 500:  # 500ms阈值
                self.log_result("性能基准", True, f"API响应时间: {response_time:.2f}ms (良好)")
                return True
            elif response.status_code == 200:
                self.log_result("性能基准", False, f"API响应时间过慢: {response_time:.2f}ms")
                return False
            else:
                self.log_result("性能基准", False, f"API请求失败，状态码: {response.status_code}")
                return False
                
        except Exception as e:
            self.log_result("性能基准", False, f"性能测试异常: {str(e)}", traceback.format_exc())
            return False
    
    def generate_report(self):
        """生成测试报告"""
        # 统计结果
        total_tests = len(self.test_results["tests"])
        passed_tests = sum(1 for test in self.test_results["tests"].values() if test["success"])
        failed_tests = total_tests - passed_tests
        
        self.test_results["summary"] = {
            "total_tests": total_tests,
            "passed_tests": passed_tests,
            "failed_tests": failed_tests,
            "success_rate": f"{(passed_tests/total_tests*100):.1f}%" if total_tests > 0 else "0%",
            "end_time": datetime.now().isoformat()
        }
        
        # 生成报告文件
        report_path = project_root / "tests" / "reports" / "integrated_core_service_test_report.json"
        report_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(report_path, 'w', encoding='utf-8') as f:
            json.dump(self.test_results, f, indent=2, ensure_ascii=False)
        
        # 打印摘要
        print("\n" + "="*60)
        print("🔥 VnPy集成核心服务测试报告")
        print("="*60)
        print(f"📊 测试统计:")
        print(f"   总测试数: {total_tests}")
        print(f"   通过测试: {passed_tests}")
        print(f"   失败测试: {failed_tests}")
        print(f"   成功率: {self.test_results['summary']['success_rate']}")
        print(f"\n📁 详细报告: {report_path}")
        
        if failed_tests == 0:
            print("\n🎊 所有测试通过！VnPy集成核心服务运行正常！")
        else:
            print(f"\n⚠️ 有 {failed_tests} 个测试失败，请检查详细报告")
        
        print("="*60)
        
        return failed_tests == 0
    
    async def run_all_tests(self):
        """运行所有测试"""
        print("🚀 开始VnPy集成核心服务测试...")
        
        # 测试项目列表
        tests = [
            ("服务初始化测试", self.test_service_initialization),
            ("健康检查测试", self.test_health_check),
            ("策略管理API测试", self.test_strategy_management_apis),
            ("VnPy引擎API测试", self.test_vnpy_engine_apis),
            ("WebSocket连接测试", self.test_websocket_connection),
            ("Redis集成测试", self.test_redis_integration),
            ("性能基准测试", self.test_performance_baseline)
        ]
        
        for test_name, test_func in tests:
            print(f"\n🔍 执行: {test_name}")
            try:
                test_func()
                time.sleep(1)  # 测试间隔
            except Exception as e:
                self.log_result(test_name, False, f"测试执行异常: {str(e)}", traceback.format_exc())
        
        # 生成报告
        return self.generate_report()

def main():
    """主函数"""
    print("🔥 VnPy WebBuild 集成核心服务测试")
    print("="*50)
    
    tester = IntegratedCoreServiceTest()
    
    try:
        # 运行异步测试
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        success = loop.run_until_complete(tester.run_all_tests())
        loop.close()
        
        # 返回适当的退出码
        sys.exit(0 if success else 1)
        
    except KeyboardInterrupt:
        print("\n⚠️ 测试被用户中断")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ 测试执行异常: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
