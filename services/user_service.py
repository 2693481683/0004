from datetime import datetime
from models import db, User, Venue
from werkzeug.security import generate_password_hash, check_password_hash

class UserService:
    @staticmethod
    def create_user(username, password, name, role, email=None, phone=None):
        if User.query.filter_by(username=username).first():
            return None, '用户名已存在'
        
        if role not in User.ROLES:
            return None, '无效的用户角色'
        
        user = User(
            username=username,
            password=generate_password_hash(password),
            name=name,
            role=role,
            email=email,
            phone=phone
        )
        db.session.add(user)
        db.session.commit()
        return user, '用户创建成功'
    
    @staticmethod
    def authenticate(username, password):
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            if not user.is_active:
                return None, '用户已被禁用'
            return user, '登录成功'
        return None, '用户名或密码错误'
    
    @staticmethod
    def get_user_by_id(user_id):
        return User.query.get(user_id)
    
    @staticmethod
    def get_user_by_username(username):
        return User.query.filter_by(username=username).first()
    
    @staticmethod
    def update_user(user_id, **kwargs):
        user = User.query.get(user_id)
        if not user:
            return None, '用户不存在'
        
        for key, value in kwargs.items():
            if key == 'password':
                setattr(user, key, generate_password_hash(value))
            elif hasattr(user, key):
                setattr(user, key, value)
        
        db.session.commit()
        return user, '用户信息更新成功'
    
    @staticmethod
    def delete_user(user_id):
        user = User.query.get(user_id)
        if not user:
            return False, '用户不存在'
        
        user.is_active = False
        db.session.commit()
        return True, '用户已禁用'
    
    @staticmethod
    def get_all_users(role=None):
        query = User.query
        if role:
            query = query.filter_by(role=role)
        return query.all()
    
    @staticmethod
    def get_users_by_role(role):
        return User.query.filter_by(role=role, is_active=True).all()
    
    @staticmethod
    def get_approvers_for_level(level):
        role_mapping = {
            1: 'manager',
            2: 'manager',
            3: 'admin',
            4: 'admin'
        }
        role = role_mapping.get(level)
        if role:
            return User.query.filter_by(role=role, is_active=True).all()
        return []
