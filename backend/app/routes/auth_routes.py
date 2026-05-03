from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import create_access_token, create_refresh_token, jwt_required, get_jwt_identity
from bson.objectid import ObjectId
from datetime import datetime, timezone, timedelta
from app import bcrypt, db
from app.utils.helpers import format_response

bp = Blueprint('auth', __name__)

@bp.route('/register', methods=['POST'])
def register():
    data = request.get_json()
    
    if not data or 'phone' not in data or 'password' not in data:
        return jsonify(format_response(message='手机号和密码为必填项', code=400)), 400
    
    existing_user = db.users.find_one({'phone': data['phone']})
    if existing_user:
        return jsonify(format_response(message='该手机号已注册', code=400)), 400
    
    hashed_password = bcrypt.generate_password_hash(data['password']).decode('utf-8')
    
    user = {
        'phone': data['phone'],
        'password': hashed_password,
        'nickname': data.get('nickname', f'用户{data["phone"][-4:]}'),
        'avatar': data.get('avatar', ''),
        'role': data.get('role', 'user'),
        'latitude': data.get('latitude'),
        'longitude': data.get('longitude'),
        'address': data.get('address', ''),
        'points': 0,
        'is_volunteer': data.get('is_volunteer', False),
        'health_profile': None,
        'created_at': datetime.now(timezone.utc),
        'updated_at': datetime.now(timezone.utc)
    }
    
    result = db.users.insert_one(user)
    user['_id'] = str(result.inserted_id)
    user.pop('password')
    
    access_token = create_access_token(identity=str(result.inserted_id))
    refresh_token = create_refresh_token(identity=str(result.inserted_id))
    
    return jsonify(format_response({
        'user': user,
        'access_token': access_token,
        'refresh_token': refresh_token
    }, message='注册成功')), 201

@bp.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    
    if not data or 'phone' not in data or 'password' not in data:
        return jsonify(format_response(message='手机号和密码为必填项', code=400)), 400
    
    user = db.users.find_one({'phone': data['phone']})
    if not user or not bcrypt.check_password_hash(user['password'], data['password']):
        return jsonify(format_response(message='手机号或密码错误', code=401)), 401
    
    user['_id'] = str(user['_id'])
    user.pop('password')
    
    access_token = create_access_token(identity=user['_id'])
    refresh_token = create_refresh_token(identity=user['_id'])
    
    return jsonify(format_response({
        'user': user,
        'access_token': access_token,
        'refresh_token': refresh_token
    }, message='登录成功')), 200

@bp.route('/refresh', methods=['POST'])
@jwt_required(refresh=True)
def refresh():
    current_user = get_jwt_identity()
    access_token = create_access_token(identity=current_user)
    return jsonify(format_response({'access_token': access_token}, 'Token刷新成功')), 200

@bp.route('/profile', methods=['GET'])
@jwt_required()
def get_profile():
    current_user = get_jwt_identity()
    
    user = db.users.find_one({'_id': ObjectId(current_user)})
    if not user:
        return jsonify(format_response(message='用户不存在', code=404)), 404
    
    user['_id'] = str(user['_id'])
    user.pop('password')
    
    return jsonify(format_response(user)), 200

@bp.route('/profile', methods=['PUT'])
@jwt_required()
def update_profile():
    current_user = get_jwt_identity()
    data = request.get_json()
    
    allowed_fields = ['nickname', 'avatar', 'latitude', 'longitude', 'address', 'is_volunteer']
    update_data = {k: v for k, v in data.items() if k in allowed_fields}
    update_data['updated_at'] = datetime.now(timezone.utc)
    
    result = db.users.update_one(
        {'_id': ObjectId(current_user)},
        {'$set': update_data}
    )
    
    if result.matched_count == 0:
        return jsonify(format_response(message='用户不存在', code=404)), 404
    
    user = db.users.find_one({'_id': ObjectId(current_user)})
    user['_id'] = str(user['_id'])
    user.pop('password')
    
    return jsonify(format_response(user, '更新成功')), 200
