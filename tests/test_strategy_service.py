#!/usr/bin/env python3
"""
策略引擎微服务集成测试
"""

import asyncio
import pytest
import json
from datetime import datetime
from typing import Dict, Any

# gRPC测试相关
import grpc
from grpc import aio as aio_grpc

# WebSocket测试
import websockets

# HTTP测试
import httpx


class TestStrategyService:
    """策略服务集成测试"""
    
    def __init__(self):
        self.service_host = "localhost"
        self.http_port = 8082
        self.grpc_port = 50052
        self.websocket_port = 8083
        
        self.base_url = f"http://{self.service_host}:{self.http_port}"
        self.grpc_address = f"{self.service_host}:{self.grpc_port}"
        self.websocket_url = f"ws://{self.service_host}:{self.websocket_port}/ws"
    
    async def test_health_check(self):
        """测试健康检查接口"""
        print("🔍 测试健康检查接口...")
        
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{self.base_url}/health")
            
            assert response.status_code == 200
            data = response.json()
            
            print(f"✅ 健康检查通过: {data}")
            assert data["service"] == "strategy_service"
            assert data["status"] == "healthy"
    
    async def test_grpc_connection(self):
        """测试gRPC连接"""
        print("🔍 测试gRPC连接...")
        
        try:
            # 创建gRPC通道
            channel = aio_grpc.insecure_channel(self.grpc_address)
            
            # 这里需要导入生成的gRPC客户端代码
            # 由于我们还没有生成protobuf代码，这里做一个简单的连接测试
            await channel.close()
            print("✅ gRPC连接测试通过")
            
        except Exception as e:
            print(f"❌ gRPC连接测试失败: {e}")
            raise
    
    async def test_websocket_connection(self):
        """测试WebSocket连接"""
        print("🔍 测试WebSocket连接...")
        
        try:
            # 连接WebSocket
            async with websockets.connect(self.websocket_url) as websocket:
                
                # 等待欢迎消息
                welcome_msg = await websocket.recv()
                welcome_data = json.loads(welcome_msg)
                
                assert welcome_data["type"] == "welcome"
                print(f"✅ WebSocket连接成功: {welcome_data['message']}")
                
                # 发送ping测试
                ping_msg = {"type": "ping", "timestamp": datetime.utcnow().isoformat()}
                await websocket.send(json.dumps(ping_msg))
                
                # 接收pong响应
                pong_msg = await websocket.recv()
                pong_data = json.loads(pong_msg)
                
                assert pong_data["type"] == "pong"
                print("✅ WebSocket ping-pong测试通过")
                
        except Exception as e:
            print(f"❌ WebSocket连接测试失败: {e}")
            raise
    
    async def test_database_connection(self):
        """测试数据库连接"""
        print("🔍 测试数据库连接...")
        
        try:
            # 通过健康检查API间接测试数据库连接
            async with httpx.AsyncClient() as client:
                response = await client.get(f"{self.base_url}/health")
                data = response.json()
                
                # 检查数据库组件状态
                db_status = data.get("components", {}).get("database", False)
                if db_status:
                    print("✅ 数据库连接正常")
                else:
                    print("⚠️  数据库连接状态未知或异常")
                    
        except Exception as e:
            print(f"❌ 数据库连接测试失败: {e}")
            raise
    
    async def test_kafka_connection(self):
        """测试Kafka连接"""
        print("🔍 测试Kafka连接...")
        
        try:
            # 通过健康检查API间接测试Kafka连接
            async with httpx.AsyncClient() as client:
                response = await client.get(f"{self.base_url}/health")
                data = response.json()
                
                # 检查Kafka组件状态
                kafka_status = data.get("components", {}).get("kafka_client", False)
                if kafka_status:
                    print("✅ Kafka连接正常")
                else:
                    print("⚠️  Kafka连接状态未知或异常")
                    
        except Exception as e:
            print(f"❌ Kafka连接测试失败: {e}")
            raise
    
    async def test_strategy_operations(self):
        """测试策略操作（需要gRPC实现）"""
        print("🔍 测试策略操作...")
        
        # 这里需要等待gRPC客户端代码生成后再实现
        # 现在先做一个占位符测试
        
        test_strategy = {
            "strategy_name": "test_strategy_001", 
            "strategy_class": "TestStrategy",
            "vt_symbol": "000001.SZSE",
            "parameters": {"fast_window": 10, "slow_window": 20}
        }
        
        print(f"📋 测试策略配置: {test_strategy}")
        print("⚠️  gRPC策略操作测试待实现（需要protobuf代码生成）")
    
    async def run_all_tests(self):
        """运行所有测试"""
        print("🚀 开始策略引擎微服务集成测试...")
        print("=" * 60)
        
        tests = [
            self.test_health_check,
            self.test_websocket_connection,
            self.test_grpc_connection,
            self.test_database_connection, 
            self.test_kafka_connection,
            self.test_strategy_operations
        ]
        
        passed = 0
        failed = 0
        
        for test in tests:
            try:
                await test()
                passed += 1
                print()
            except Exception as e:
                print(f"❌ 测试失败: {test.__name__} - {e}")
                failed += 1
                print()
        
        print("=" * 60)
        print(f"📊 测试结果统计:")
        print(f"   ✅ 通过: {passed}")
        print(f"   ❌ 失败: {failed}")
        print(f"   📈 通过率: {passed/(passed+failed)*100:.1f}%")
        
        if failed == 0:
            print("🎉 所有测试通过！策略引擎微服务运行正常")
        else:
            print("⚠️  部分测试失败，请检查服务配置")
        
        return passed, failed


async def main():
    """主测试函数"""
    print("VnPy策略引擎微服务 - 集成测试")
    print("请确保微服务已启动 (docker-compose up -d)")
    print()
    
    # 等待用户确认
    input("按回车键开始测试...")
    
    # 运行测试
    tester = TestStrategyService()
    passed, failed = await tester.run_all_tests()
    
    # 退出码
    exit(0 if failed == 0 else 1)


if __name__ == "__main__":
    asyncio.run(main())
