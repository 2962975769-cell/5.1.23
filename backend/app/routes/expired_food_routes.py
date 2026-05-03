from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from bson.objectid import ObjectId
from datetime import datetime, timezone, timedelta
from app import db
from app.utils.helpers import format_response, is_within_radius, calculate_volunteer_points, calculate_discount_amount

bp = Blueprint('expired_food', __name__)

@bp.route('/publish', methods=['POST'])
@jwt_required()
def publish_expired_food():
    current_user = get_jwt_identity()
    data = request.get_json()
    
    merchant = db.merchants.find_one({'user_id': current_user})
    if not merchant:
        return jsonify(format_response(message='您不是商家', code=403)), 403
    
    required_fields = ['name', 'original_price', 'description', 'expire_time']
    if not data or not all(field in data for field in required_fields):
        return jsonify(format_response(message='缺少必要信息', code=400)), 400
    
    original_price = float(data['original_price'])
    discount_rate = current_app.config['EXPIRED_FOOD_DISCOUNT']
    discounted_price = calculate_discount_amount(original_price, discount_rate)
    
    expire_hours = data.get('expire_hours', 2)
    expire_time = datetime.now(timezone.utc) + timedelta(hours=expire_hours)
    
    expired_food = {
        'merchant_id': str(merchant['_id']),
        'merchant_name': merchant['name'],
        'name': data['name'],
        'description': data.get('description', ''),
        'image': data.get('image', ''),
        'original_price': original_price,
        'discounted_price': discounted_price,
        'discount_rate': discount_rate,
        'quantity': int(data.get('quantity', 1)),
        'latitude': merchant['latitude'],
        'longitude': merchant['longitude'],
        'address': merchant['address'],
        'categories': data.get('categories', []),
        'nutritional_info': data.get('nutritional_info', {}),
        'expire_time': expire_time,
        'status': 'available',
        'reserve_time': None,
        'reserved_by': None,
        'volunteer_id': None,
        'created_at': datetime.now(timezone.utc),
        'updated_at': datetime.now(timezone.utc)
    }
    
    result = db.expired_food.insert_one(expired_food)
    expired_food['_id'] = str(result.inserted_id)
    
    return jsonify(format_response(expired_food, '临期食援发布成功')), 201

@bp.route('/nearby', methods=['GET'])
def get_nearby_expired_food():
    try:
        lat = float(request.args.get('latitude'))
        lon = float(request.args.get('longitude'))
    except (TypeError, ValueError):
        return jsonify(format_response(message='经纬度参数错误', code=400)), 400
    
    page = int(request.args.get('page', 1))
    page_size = int(request.args.get('page_size', 20))
    category = request.args.get('category')
    
    query = {
        'status': 'available',
        'expire_time': {'$gt': datetime.now(timezone.utc)},
        'quantity': {'$gt': 0}
    }
    if category:
        query['categories'] = category
    
    all_items = list(db.expired_food.find(query))
    nearby_items = []
    
    for item in all_items:
        if is_within_radius(lat, lon, item['latitude'], item['longitude']):
            item['_id'] = str(item['_id'])
            item['time_remaining'] = int((item['expire_time'] - datetime.now(timezone.utc)).total_seconds() / 60)
            nearby_items.append(item)
    
    nearby_items.sort(key=lambda x: x['time_remaining'])
    
    start = (page - 1) * page_size
    end = start + page_size
    paginated = nearby_items[start:end]
    
    return jsonify(format_response({
        'items': paginated,
        'pagination': {
            'page': page,
            'page_size': page_size,
            'total': len(nearby_items),
            'total_pages': (len(nearby_items) + page_size - 1) // page_size
        }
    })), 200

@bp.route('/<item_id>', methods=['GET'])
def get_expired_food(item_id):
    try:
        item = db.expired_food.find_one({'_id': ObjectId(item_id)})
    except:
        return jsonify(format_response(message='餐食不存在', code=404)), 404
    
    if not item:
        return jsonify(format_response(message='餐食不存在', code=404)), 404
    
    item['_id'] = str(item['_id'])
    item['time_remaining'] = int((item['expire_time'] - datetime.now(timezone.utc)).total_seconds() / 60)
    
    return jsonify(format_response(item)), 200

@bp.route('/merchant/items', methods=['GET'])
@jwt_required()
def get_merchant_expired_food():
    current_user = get_jwt_identity()
    
    merchant = db.merchants.find_one({'user_id': current_user})
    if not merchant:
        return jsonify(format_response(message='您不是商家', code=403)), 403
    
    status = request.args.get('status')
    page = int(request.args.get('page', 1))
    page_size = int(request.args.get('page_size', 20))
    
    query = {'merchant_id': str(merchant['_id'])}
    if status:
        query['status'] = status
    
    skip = (page - 1) * page_size
    items = list(db.expired_food.find(
        query,
        sort=[('created_at', -1)],
        skip=skip,
        limit=page_size
    ))
    
    for item in items:
        item['_id'] = str(item['_id'])
        if item.get('expire_time'):
            item['time_remaining'] = int((item['expire_time'] - datetime.now(timezone.utc)).total_seconds() / 60)
    
    total = db.expired_food.count_documents(query)
    
    return jsonify(format_response({
        'items': items,
        'pagination': {
            'page': page,
            'page_size': page_size,
            'total': total,
            'total_pages': (total + page_size - 1) // page_size
        }
    })), 200

@bp.route('/volunteer/deliveries', methods=['GET'])
@jwt_required()
def get_volunteer_deliveries():
    current_user = get_jwt_identity()
    
    user = db.users.find_one({'_id': ObjectId(current_user)})
    if not user or not user.get('is_volunteer'):
        return jsonify(format_response(message='您不是志愿者', code=403)), 403
    
    status = request.args.get('status', 'available')
    
    if status == 'available':
        try:
            lat = float(request.args.get('latitude'))
            lon = float(request.args.get('longitude'))
        except (TypeError, ValueError):
            return jsonify(format_response(message='经纬度参数错误', code=400)), 400
        
        query = {
            'status': 'reserved',
            'volunteer_id': None,
            'expire_time': {'$gt': datetime.now(timezone.utc)}
        }
        
        all_items = list(db.expired_food.find(query))
        nearby_items = []
        
        for item in all_items:
            if is_within_radius(lat, lon, item['latitude'], item['longitude']):
                item['_id'] = str(item['_id'])
                item['time_remaining'] = int((item['expire_time'] - datetime.now(timezone.utc)).total_seconds() / 60)
                nearby_items.append(item)
        
        return jsonify(format_response(nearby_items)), 200
    
    else:
        query = {'volunteer_id': current_user}
        if status:
            query['status'] = status
        
        items = list(db.expired_food.find(query, sort=[('created_at', -1)]))
        
        for item in items:
            item['_id'] = str(item['_id'])
        
        return jsonify(format_response(items)), 200

@bp.route('/<item_id>/accept-delivery', methods=['POST'])
@jwt_required()
def accept_delivery(item_id):
    current_user = get_jwt_identity()
    
    user = db.users.find_one({'_id': ObjectId(current_user)})
    if not user or not user.get('is_volunteer'):
        return jsonify(format_response(message='您不是志愿者', code=403)), 403
    
    try:
        item = db.expired_food.find_one({'_id': ObjectId(item_id)})
    except:
        return jsonify(format_response(message='餐食不存在', code=404)), 404
    
    if not item:
        return jsonify(format_response(message='餐食不存在', code=404)), 404
    
    if item['status'] != 'reserved':
        return jsonify(format_response(message='该餐食当前不可配送', code=400)), 400
    
    if item.get('volunteer_id'):
        return jsonify(format_response(message='该餐食已被其他志愿者承接', code=400)), 400
    
    db.expired_food.update_one(
        {'_id': ObjectId(item_id)},
        {'$set': {
            'volunteer_id': current_user,
            'status': 'in_delivery',
            'updated_at': datetime.now(timezone.utc)
        }}
    )
    
    updated = db.expired_food.find_one({'_id': ObjectId(item_id)})
    updated['_id'] = str(updated['_id'])
    
    return jsonify(format_response(updated, '承接配送成功')), 200

@bp.route('/<item_id>/complete-delivery', methods=['POST'])
@jwt_required()
def complete_delivery(item_id):
    current_user = get_jwt_identity()
    
    try:
        item = db.expired_food.find_one({'_id': ObjectId(item_id)})
    except:
        return jsonify(format_response(message='餐食不存在', code=404)), 404
    
    if not item or item.get('volunteer_id') != current_user:
        return jsonify(format_response(message='无权限操作', code=403)), 403
    
    if item['status'] != 'in_delivery':
        return jsonify(format_response(message='配送状态不正确', code=400)), 400
    
    data = request.get_json() or {}
    distance = data.get('distance', 0)
    
    points_earned = calculate_volunteer_points(distance)
    
    db.expired_food.update_one(
        {'_id': ObjectId(item_id)},
        {'$set': {
            'status': 'completed',
            'completed_at': datetime.now(timezone.utc),
            'updated_at': datetime.now(timezone.utc)
        }}
    )
    
    db.users.update_one(
        {'_id': ObjectId(current_user)},
        {'$inc': {'points': points_earned}, '$set': {'updated_at': datetime.now(timezone.utc)}}
    )
    
    db.points_history.insert_one({
        'user_id': current_user,
        'points': points_earned,
        'type': 'earn',
        'source': 'volunteer',
        'description': '志愿者配送获得积分',
        'expired_food_id': item_id,
        'created_at': datetime.now(timezone.utc)
    })
    
    user = db.users.find_one({'_id': ObjectId(current_user)})
    
    return jsonify(format_response({
        'points_earned': points_earned,
        'current_points': user.get('points', 0)
    }, '配送完成，积分已发放')), 200

@bp.route('/<item_id>', methods=['DELETE'])
@jwt_required()
def cancel_expired_food(item_id):
    current_user = get_jwt_identity()
    
    merchant = db.merchants.find_one({'user_id': current_user})
    if not merchant:
        return jsonify(format_response(message='您不是商家', code=403)), 403
    
    try:
        item = db.expired_food.find_one({'_id': ObjectId(item_id)})
    except:
        return jsonify(format_response(message='餐食不存在', code=404)), 404
    
    if not item or item['merchant_id'] != str(merchant['_id']):
        return jsonify(format_response(message='无权限操作', code=403)), 403
    
    if item['status'] != 'available':
        return jsonify(format_response(message='该餐食已被预订，无法取消', code=400)), 400
    
    db.expired_food.delete_one({'_id': ObjectId(item_id)})
    
    return jsonify(format_response(message='已取消发布')), 200
