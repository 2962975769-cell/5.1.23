import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key')
    JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY', 'jwt-secret-key')
    
    MONGODB_URI = os.getenv('MONGODB_URI', 'mongodb://localhost:27017/community_fresh')
    MONGODB_NAME = os.getenv('MONGODB_NAME', 'community_fresh')
    
    REDIS_HOST = os.getenv('REDIS_HOST', 'localhost')
    REDIS_PORT = int(os.getenv('REDIS_PORT', 6379))
    REDIS_PASSWORD = os.getenv('REDIS_PASSWORD', None)
    REDIS_DB = int(os.getenv('REDIS_DB', 0))
    
    AMAP_KEY = os.getenv('AMAP_KEY', '')
    
    RADIUS_LIMIT = float(os.getenv('RADIUS_LIMIT', 1.0))
    GROUP_BUY_DISCOUNT = float(os.getenv('GROUP_BUY_DISCOUNT', 0.7))
    GROUP_BUY_MIN_MEMBERS = int(os.getenv('GROUP_BUY_MIN_MEMBERS', 5))
    
    EXPIRED_FOOD_DISCOUNT = float(os.getenv('EXPIRED_FOOD_DISCOUNT', 0.3))
    VOLUNTEER_POINTS_PER_DELIVERY = int(os.getenv('VOLUNTEER_POINTS_PER_DELIVERY', 10))
    
    JSON_AS_ASCII = False
    JSONIFY_MIMETYPE = 'application/json; charset=utf-8'

class DevelopmentConfig(Config):
    DEBUG = True

class ProductionConfig(Config):
    DEBUG = False
    SECRET_KEY = os.getenv('SECRET_KEY')
    JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY')

config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}
