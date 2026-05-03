from flask import Flask
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_bcrypt import Bcrypt
from pymongo import MongoClient
import redis

from config import config

bcrypt = Bcrypt()
jwt = JWTManager()
mongo_client = None
db = None
redis_client = None

def create_app(config_name='default'):
    global mongo_client, db, redis_client
    
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    
    CORS(app, supports_credentials=True)
    bcrypt.init_app(app)
    jwt.init_app(app)
    
    mongo_client = MongoClient(app.config['MONGODB_URI'])
    db = mongo_client[app.config['MONGODB_NAME']]
    
    redis_client = redis.StrictRedis(
        host=app.config['REDIS_HOST'],
        port=app.config['REDIS_PORT'],
        password=app.config['REDIS_PASSWORD'],
        db=app.config['REDIS_DB'],
        decode_responses=True
    )
    
    from app.routes import auth_routes, user_routes, merchant_routes, \
        group_buy_routes, order_routes, expired_food_routes, \
        health_routes, amap_routes, carbon_routes, community_leader_routes
    
    app.register_blueprint(auth_routes.bp, url_prefix='/api/auth')
    app.register_blueprint(user_routes.bp, url_prefix='/api/users')
    app.register_blueprint(merchant_routes.bp, url_prefix='/api/merchants')
    app.register_blueprint(group_buy_routes.bp, url_prefix='/api/group-buy')
    app.register_blueprint(order_routes.bp, url_prefix='/api/orders')
    app.register_blueprint(expired_food_routes.bp, url_prefix='/api/expired-food')
    app.register_blueprint(health_routes.bp, url_prefix='/api/health')
    app.register_blueprint(amap_routes.bp, url_prefix='/api/amap')
    app.register_blueprint(carbon_routes.bp, url_prefix='/api/carbon')
    app.register_blueprint(community_leader_routes.bp, url_prefix='/api/community-leader')
    
    @app.route('/')
    def index():
        return {'message': '社区拼鲜外卖协同平台 API v1.0'}, 200
    
    @app.route('/health')
    def health_check():
        return {'status': 'healthy', 'version': '1.0.0'}, 200
    
    return app
