import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE_URL = f'sqlite:///{os.path.join(BASE_DIR, "gym_management.db")}'

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'gym-management-secret-key-2024'
    SQLALCHEMY_DATABASE_URI = DATABASE_URL
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    APPROVAL_LEVELS = {
        'level1': '场馆管理员',
        'level2': '部门主管',
        'level3': '财务审批',
        'level4': '分管领导'
    }
    
    BUDGET_WARNING_THRESHOLD = 0.8
