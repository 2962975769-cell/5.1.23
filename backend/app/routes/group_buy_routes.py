from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from bson.objectid import ObjectId
from datetime import datetime, timezone, timedelta
import json
from app import db, redis_client
from app.utils.helpers import format_response, is_within_radius, generate_group_buy_code, calculate_discount_amount

bp = Blueprint('group_buy', __name__)

REDIS_GROUP_BUY_PREFIX = 'group_buy:'
REDIS_GROUP_BUY_MEMBERS_PREFIX = 'group_buy:members:'
REDIS_EXPIRE_SECONDS = 3600 * 24

def cache_group_buy(group_buy):
    key = f"{REDIS_GROUP_BUY_PREFIX}{group_buy['_id']}"
    redis_client.setex(key, REDIS_EXPIRE_SECONDS, json.dumps(group_buy, default=str))

def cache_group_buy_members(group_buy_id, members):
    key = f"{REDIS_GROUP_BUY_MEMBERS_PREFIX}{group_buy_id}"
    redis_client.setex(key, REDIS_EXPIRE_SECONDS, json.dumps(members, default=str))

def get_cached_group_buy(group_buy_id):
    key = f"{REDIS_GROUP_BUY_PREFIX}{group_buy_id}"
    data = redis_client.get(key)
    return json.loads(data) if data else None

def get_cached_group_buy_members(group_buy_id):
    key = f"{REDIS_GROUP_BUY_MEMBERS_PREFIX}{group_buy_id}"
    data = redis_client.get(key)
    return json.loads(data) if data else None

@bp.route('/create', methods=['POST'])
@jwt_required()
def create_group_buy():
    current_user = get_jwt_identity()
    data = request.get_json()
    
    required_fields = ['merchant_id', 'dish_ids', 'pickup_time', 'latitude', 'longitude', 'pickup_location']
    if not data or not all(field in data for field in required_fields):
        return jsonify(format_response(message='缺少必要信息', code=400)), 400
    
    merchant = db.merchants.find_one({'_id': ObjectId(data['merchant_id'])})
    if not merchant or merchant['status'] != 'active' or not merchant['is_verified']:
        return jsonify(format_response(message='商家不可用', code=400)), 400
    
    dishes = []
    total_price = 0
    for dish_id in data['dish_ids']:
        dish = db.dishes.find_one({'_id': ObjectId(dish_id), 'merchant_id': data['merchant_id']})
        if not dish or dish['status'] != 'active':
            return jsonify(format_response(message=f'菜品 {dish_id} 不可用', code=400)), 400
        dishes.append({
            'dish_id': str(dish['_id']),
            'name': dish['name'],
            'price': dish['price'],
            'quantity': 1
        })
        total_price += dish['price']
    
    discount_rate = current_app.config['GROUP_BUY_DISCOUNT']
    discounted_price = calculate_discount_amount(total_price, discount_rate)
    
    group_buy = {
        'creator_id': current_user,
        'merchant_id': data['merchant_id'],
        'merchant_name': merchant['name'],
        'merchant_latitude': merchant['latitude'],
        'merchant_longitude': merchant['longitude'],
        'dishes': dishes,
        'total_price': total_price,
        'discounted_price': discounted_price,
        'discount_rate': discount_rate,
        'min_members': current_app.config['GROUP_BUY_MIN_MEMBERS'],
        'current_members': 1,
        'latitude': data['latitude'],
        'longitude': data['longitude'],
        'pickup_location': data['pickup_location'],
        'pickup_time': data['pickup_time'],
        'code': generate_group_buy_code(),
        'status': 'pending',
        'expires_at': datetime.now(timezone.utc) + timedelta(hours=2),
        'created_at': datetime.now(timezone.utc),
        'updated_at': datetime.now(timezone.utc)
    }
    
    result = db.group_buys.insert_one(group_buy)
    group_buy['_id'] = str(result.inserted_id)
    
    member = {
        'user_id': current_user,
        'join_time': datetime.now(timezone.utc).isoformat(),
        'dishes': dishes,
        'total_price': total_price,
        'status': 'joined'
    }
    db.group_buy_members.insert_one({
        'group_buy_id': str(result.inserted_id),
        **member
    })
    
    cache_group_buy(group_buy)
    cache_group_buy_members(str(result.inserted_id), [member])
    
    return jsonify(format_response(group_buy, '拼单创建成功')), 201

@bp.route('/nearby', methods=['GET'])
def get_nearby_group_buys():
    try:
        lat = float(request.args.get('latitude'))
        lon = float(request.args.get('longitude'))
    except (TypeError, ValueError):
        return jsonify(format_response(message='经纬度参数错误', code=400)), 400
    
    status = request.args.get('status', 'pending')
    page = int(request.args.get('page', 1))
    page_size = int(request.args.get('page_size', 20))
    
    query = {'status': status, 'expires_at': {'$gt': datetime.now(timezone.utc)}}
    
    all_group_buys = list(db.group_buys.find(query))
    nearby_group_buys = []
    
    for gb in all_group_buys:
        if is_within_radius(lat, lon, gb['latitude'], gb['longitude']):
            gb['_id'] = str(gb['_id'])
            nearby_group_buys.append(gb)
    
    start = (page - 1) * page_size
    end = start + page_size
    paginated = nearby_group_buys[start:end]
    
    return jsonify(format_response({
        'group_buys': paginated,
        'pagination': {
            'page': page,
            'page_size': page_size,
            'total': len(nearby_group_buys),
            'total_pages': (len(nearby_group_buys) + page_size - 1) // page_size
        }
    })), 200

@bp.route('/<group_buy_id>', methods=['GET'])
def get_group_buy(group_buy_id):
    cached = get_cached_group_buy(group_buy_id)
    if cached:
        cached_members = get_cached_group_buy_members(group_buy_id)
        if cached_members:
            cached['members'] = cached_members
        return jsonify(format_response(cached)), 200
    
    try:
        group_buy = db.group_buys.find_one({'_id': ObjectId(group_buy_id)})
    except:
        return jsonify(format_response(message='拼单不存在', code=404)), 404
    
    if not group_buy:
        return jsonify(format_response(message='拼单不存在', code=404)), 404
    
    group_buy['_id'] = str(group_buy['_id'])
    
    members = list(db.group_buy_members.find({'group_buy_id': group_buy_id}))
    for member in members:
        member['_id'] = str(member['_id'])
    
    group_buy['members'] = members
    
    cache_group_buy(group_buy)
    cache_group_buy_members(group_buy_id, members)
    
    return jsonify(format_response(group_buy)), 200

@bp.route('/<group_buy_id>/join', methods=['POST'])
@jwt_required()
def join_group_buy(group_buy_id):
    current_user = get_jwt_identity()
    data = request.get_json()
    
    try:
        group_buy = db.group_buys.find_one({'_id': ObjectId(group_buy_id)})
    except:
        return jsonify(format_response(message='拼单不存在', code=404)), 404
    
    if not group_buy:
        return jsonify(format_response(message='拼单不存在', code=404)), 404
    
    if group_buy['status'] != 'pending':
        return jsonify(format_response(message='拼单已结束或已取消', code=400)), 400
    
    if group_buy['expires_at'] < datetime.now(timezone.utc):
        return jsonify(format_response(message='拼单已过期', code=400)), 400
    
    existing_member = db.group_buy_members.find_one({
        'group_buy_id': group_buy_id,
        'user_id': current_user
    })
    if existing_member:
        return jsonify(format_response(message='您已加入该拼单', code=400)), 400
    
    if group_buy['current_members'] >= group_buy['min_members']:
        return jsonify(format_response(message='拼单人数已满', code=400)), 400
    
    if not data or 'dish_ids' not in data:
        return jsonify(format_response(message='请选择菜品', code=400)), 400
    
    dishes = []
    total_price = 0
    for dish_id in data['dish_ids']:
        dish = db.dishes.find_one({'_id': ObjectId(dish_id), 'merchant_id': group_buy['merchant_id']})
        if not dish or dish['status'] != 'active':
            return jsonify(format_response(message=f'菜品 {dish_id} 不可用', code=400)), 400
        dishes.append({
            'dish_id': str(dish['_id']),
            'name': dish['name'],
            'price': dish['price'],
            'quantity': 1
        })
        total_price += dish['price']
    
    discount_rate = current_app.config['GROUP_BUY_DISCOUNT']
    discounted_price = calculate_discount_amount(total_price, discount_rate)
    
    member = {
        'group_buy_id': group_buy_id,
        'user_id': current_user,
        'join_time': datetime.now(timezone.utc),
        'dishes': dishes,
        'total_price': total_price,
        'discounted_price': discounted_price,
        'status': 'joined'
    }
    
    db.group_buy_members.insert_one(member)
    
    new_members_count = group_buy['current_members'] + 1
    is_full = new_members_count >= group_buy['min_members']
    
    update_data = {
        'current_members': new_members_count,
        'updated_at': datetime.now(timezone.utc)
    }
    
    if is_full:
        update_data['status'] = 'confirmed'
    
    db.group_buys.update_one(
        {'_id': ObjectId(group_buy_id)},
        {'$set': update_data}
    )
    
    updated_group_buy = db.group_buys.find_one({'_id': ObjectId(group_buy_id)})
    updated_group_buy['_id'] = str(updated_group_buy['_id'])
    
    members = list(db.group_buy_members.find({'group_buy_id': group_buy_id}))
    for m in members:
        m['_id'] = str(m['_id'])
    
    cache_group_buy(updated_group_buy)
    cache_group_buy_members(group_buy_id, members)
    
    return jsonify(format_response({
        'group_buy': updated_group_buy,
        'members': members,
        'is_full': is_full
    }, '加入拼单成功')), 200

@bp.route('/<group_buy_id>/cancel', methods=['POST'])
@jwt_required()
def cancel_group_buy(group_buy_id):
    current_user = get_jwt_identity()
    
    try:
        group_buy = db.group_buys.find_one({'_id': ObjectId(group_buy_id)})
    except:
        return jsonify(format_response(message='拼单不存在', code=404)), 404
    
    if not group_buy:
        return jsonify(format_response(message='拼单不存在', code=404)), 404
    
    if group_buy['creator_id'] != current_user:
        return jsonify(format_response(message='只有发起人可以取消拼单', code=403)), 403
    
    if group_buy['status'] != 'pending':
        return jsonify(format_response(message='拼单已确认，无法取消', code=400)), 400
    
    db.group_buys.update_one(
        {'_id': ObjectId(group_buy_id)},
        {'$set': {'status': 'cancelled', 'updated_at': datetime.now(timezone.utc)}}
    )
    
    redis_client.delete(f"{REDIS_GROUP_BUY_PREFIX}{group_buy_id}")
    redis_client.delete(f"{REDIS_GROUP_BUY_MEMBERS_PREFIX}{group_buy_id}")
    
    return jsonify(format_response(message='拼单已取消')), 200
