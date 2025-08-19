#!/usr/bin/env python3
"""检查数据库中的用户信息"""

from src.domain.user.user_database_service import user_db_service

def main():
    try:
        db_service = user_db_service
        
        # 直接从数据库查询所有用户
        from src.models.web_models import WebUser
        db = db_service.get_db_session()
        try:
            users = db.query(WebUser).all()
        finally:
            db.close()
        
        print(f"数据库中的用户数量: {len(users)}")
        print("-" * 50)
        
        if users:
            for user in users:
                print(f"用户: {user.username}")
                print(f"邮箱: {user.email}")
                print(f"状态: {'活跃' if user.is_active else '禁用'}")
                print(f"角色: {user.role}")
                print(f"创建时间: {user.created_at}")
                print(f"最后登录: {user.last_login}")
                print("-" * 30)
        else:
            print("数据库中没有用户数据")
            
        # 测试特定用户的认证
        print("\n测试用户认证:")
        print("-" * 50)
        test_users = [("Alan", "123456"), ("admin", "admin123"), ("testuser", "password")]
        
        for username, password in test_users:
            result = db_service.authenticate_user(username, password)
            if result:
                print(f"✅ {username} 认证成功")
            else:
                user = db_service.get_user_by_username(username)
                if user:
                    print(f"❌ {username} 认证失败 - 密码错误或账户被禁用")
                else:
                    print(f"❌ {username} 认证失败 - 用户不存在")
            
    except Exception as e:
        print(f"检查用户数据时出错: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
