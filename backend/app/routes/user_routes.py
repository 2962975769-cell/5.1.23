from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from bson.objectid import ObjectId
from datetime import datetime, timezone
from app import db, redis_client
from app.utils.helpers import format_response, is_within_radius

bp = Blueprint('users', __name__)

@bp.route('/<user_id>/health-profile', methods=['GET'])
@jwt_required()
def get_health_profile(user_id):
    current_user = get_jwt_identity()
    if current_user != user_id:
        return jsonify(format_response(message='无权限访问', code=403)), 403
    
    user = db.users.find_one({'_id': ObjectId(user_id)})
    if not user:
        return jsonify(format_response(message='用户不存在', code=404)), 404
    
    return jsonify(format_response(user.get('health_profile', {}))), 200

@bp.route('/<user_id>/health-profile', methods=['POST', 'PUT'])
@jwt_required()
def update_health_profile(user_id):
    current_user = get_jwt_identity()
    if current_user != user_id:
        return jsonify(format_response(message='无权限访问', code=403)), 403
    
    data = request.get_json()
    if not data:
        return jsonify(format_response(message='缺少数据', code=400)), 400
    
    health_profile = {
        'height': data.get('height'),
        'weight': data.get('weight'),
        'blood_pressure': data.get('blood_pressure'),
        'blood_sugar': data.get('blood_sugar'),
        'cholesterol': data.get('cholesterol'),
        'restrictions': data.get('restrictions', []),
        'diet_preferences': data.get('diet_preferences', []),
        'health_goals': data.get('health_goals', []),
        'last_updated': datetime.now(timezone.utc)
    }
    
    result = db.users.update_one(
        {'_id': ObjectId(user_id)},
        {'$set': {'health_profile': health_profile, 'updated_at': datetime.now(timezone.utc)}}
    )
    
    if result.matched_count == 0:
        return jsonify(format_response(message='用户不存在', code=404)), 404
    
    user = db.users.find_one({'_id': ObjectId(user_id)})
    user['_id'] = str(user['_id'])
    user.pop('password')
    
    return jsonify(format_response(user.get('health_profile', {}), '健康档案更新成功')), 200

@bp.route('/<user_id>/points', methods=['GET'])
@jwt_required()
def get_points(user_id):
    current_user = get_jwt_identity()
    if current_user != user_id:
        return jsonify(format_response(message='无权限访问', code=403)), 403
    
    user = db.users.find_one({'_id': ObjectId(user_id)})
    if not user:
        return jsonify(format_response(message='用户不存在', code=404)), 404
    
    points_history = list(db.points_history.find(
        {'user_id': user_id},
        sort=[('created_at', -1)]
    ))
    
    for item in points_history:
        item['_id'] = str(item['_id'])
    
    return jsonify(format_response({
        'current_points': user.get('points', 0),
        'history': points_history
    })), 200

@bp.route('/<user_id>/orders', methods=['GET'])
@jwt_required()
def get_user_orders(user_id):
    current_user = get_jwt_identity()
    if current_user != user_id:
        return jsonify(format_response(message='无权限访问', code=403)), 403
    
    status = request.args.get('status')
    page = int(request.args.get('page', 1))
    page_size = int(request.args.get('page_size', 10))
    
    query = {'user_id': user_id}
    if status:
        query['status'] = status
    
    skip = (page - 1) * page_size
    orders = list(db.orders.find(
        query,
        sort=[('created_at', -1)],
        skip=skip,
        limit=page_size
    ))
    
    for order in orders:
        order['_id'] = str(order['_id'])
    
    total = db.orders.count_documents(query)
    
    return jsonify(format_response({
        'orders': orders,
        'pagination': {
            'page': page,
            'page_size': page_size,
            'total': total,
            'total_pages': (total + page_size - 1) // page_size
        }
    })), 200

@bp.route('/<user_id>/group-buys', methods=['GET'])
@jwt_required()
def get_user_group_buys(user_id):
    current_user = get_jwt_identity()
    if current_user != user_id:
        return jsonify(format_response(message='无权限访问', code=403)), 403
    
    status = request.args.get('status')
    
    pipeline = [
        {'$match': {'creator_id': user_id}},
        {'$lookup': {
            'from': 'merchants',
            'localField': 'merchant_id',
            'foreignField': '_id',
            'as': 'merchant'
        }},
        {'$unwind': {'path': '$merchant', 'preserveNullAndEmptyArrays': True}}
    ]
    
    if status:
        pipeline.insert(1, {'$match': {'status': status}})
    
    group_buys = list(db.group_buys.aggregate(pipeline))
    
    for gb in group_buys:
        gb['_id'] = str(gb['_id'])
        if gb.get('merchant'):
            gb['merchant']['_id'] = str(gb['merchant']['_id'])
    
    return jsonify(format_response(group_buys)), 200
