from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from bson.objectid import ObjectId
from datetime import datetime, timezone
import uuid
from app import db
from app.utils.helpers import format_response, optimize_delivery_path

bp = Blueprint('orders', __name__)

@bp.route('/create', methods=['POST'])
@jwt_required()
def create_order():
    current_user = get_jwt_identity()
    data = request.get_json()
    
    order_type = data.get('order_type', 'normal')
    
    if order_type == 'group_buy':
        return create_group_buy_order(current_user, data)
    elif order_type == 'expired_food':
        return create_expired_food_order(current_user, data)
    else:
        return create_normal_order(current_user, data)

def create_normal_order(user_id, data):
    required_fields = ['merchant_id', 'items', 'address', 'latitude', 'longitude']
    if not data or not all(field in data for field in required_fields):
        return jsonify(format_response(message='缺少必要信息', code=400)), 400
    
    merchant = db.merchants.find_one({'_id': ObjectId(data['merchant_id'])})
    if not merchant or merchant['status'] != 'active':
        return jsonify(format_response(message='商家不可用', code=400)), 400
    
    items = []
    total_amount = 0
    for item in data['items']:
        dish = db.dishes.find_one({'_id': ObjectId(item['dish_id'])})
        if not dish or dish['status'] != 'active':
            return jsonify(format_response(message='菜品不可用', code=400)), 400
        
        quantity = item.get('quantity', 1)
        items.append({
            'dish_id': str(dish['_id']),
            'name': dish['name'],
            'price': dish['price'],
            'quantity': quantity,
            'subtotal': dish['price'] * quantity
        })
        total_amount += dish['price'] * quantity
    
    order = {
        'order_no': generate_order_no(),
        'user_id': user_id,
        'merchant_id': data['merchant_id'],
        'merchant_name': merchant['name'],
        'order_type': 'normal',
        'items': items,
        'total_amount': total_amount,
        'discount_amount': 0,
        'final_amount': total_amount,
        'address': data['address'],
        'latitude': data['latitude'],
        'longitude': data['longitude'],
        'contact_name': data.get('contact_name', ''),
        'contact_phone': data.get('contact_phone', ''),
        'status': 'pending_payment',
        'payment_status': 'unpaid',
        'delivery_type': data.get('delivery_type', 'instant'),
        'delivery_fee': data.get('delivery_fee', 0),
        'packing_fee': data.get('packing_fee', 0),
        'remark': data.get('remark', ''),
        'created_at': datetime.now(timezone.utc),
        'updated_at': datetime.now(timezone.utc)
    }
    
    result = db.orders.insert_one(order)
    order['_id'] = str(result.inserted_id)
    
    return jsonify(format_response(order, '订单创建成功')), 201

def create_group_buy_order(user_id, data):
    group_buy_id = data.get('group_buy_id')
    if not group_buy_id:
        return jsonify(format_response(message='缺少拼单ID', code=400)), 400
    
    group_buy = db.group_buys.find_one({'_id': ObjectId(group_buy_id)})
    if not group_buy:
        return jsonify(format_response(message='拼单不存在', code=404)), 404
    
    if group_buy['status'] != 'confirmed':
        return jsonify(format_response(message='拼单未确认', code=400)), 400
    
    member = db.group_buy_members.find_one({
        'group_buy_id': group_buy_id,
        'user_id': user_id
    })
    if not member:
        return jsonify(format_response(message='您未加入该拼单', code=400)), 400
    
    existing_order = db.orders.find_one({
        'group_buy_id': group_buy_id,
        'user_id': user_id
    })
    if existing_order:
        existing_order['_id'] = str(existing_order['_id'])
        return jsonify(format_response(existing_order, '订单已存在')), 200
    
    order = {
        'order_no': generate_order_no(),
        'user_id': user_id,
        'merchant_id': group_buy['merchant_id'],
        'merchant_name': group_buy['merchant_name'],
        'order_type': 'group_buy',
        'group_buy_id': group_buy_id,
        'items': member['dishes'],
        'total_amount': member['total_price'],
        'discount_amount': member['total_price'] - member['discounted_price'],
        'final_amount': member['discounted_price'],
        'address': data.get('address', group_buy['pickup_location']),
        'latitude': data.get('latitude', group_buy['latitude']),
        'longitude': data.get('longitude', group_buy['longitude']),
        'pickup_time': group_buy['pickup_time'],
        'status': 'pending_payment',
        'payment_status': 'unpaid',
        'delivery_type': 'self_pickup',
        'delivery_fee': 0,
        'created_at': datetime.now(timezone.utc),
        'updated_at': datetime.now(timezone.utc)
    }
    
    result = db.orders.insert_one(order)
    order['_id'] = str(result.inserted_id)
    
    return jsonify(format_response(order, '拼单订单创建成功')), 201

def create_expired_food_order(user_id, data):
    expired_food_id = data.get('expired_food_id')
    if not expired_food_id:
        return jsonify(format_response(message='缺少临期食援ID', code=400)), 400
    
    expired_food = db.expired_food.find_one({'_id': ObjectId(expired_food_id)})
    if not expired_food:
        return jsonify(format_response(message='临期食援不存在', code=404)), 404
    
    if expired_food['status'] != 'available':
        return jsonify(format_response(message='该餐食已被领取', code=400)), 400
    
    delivery_type = data.get('delivery_type', 'self_pickup')
    allowed_delivery_types = ['self_pickup', 'volunteer_delivery']
    
    if delivery_type not in allowed_delivery_types:
        return jsonify(format_response(
            message=f'配送类型不支持，仅允许: {", ".join(allowed_delivery_types)}', 
            code=400
        )), 400
    
    if delivery_type == 'volunteer_delivery':
        user = db.users.find_one({'_id': ObjectId(user_id)})
        if not user or not user.get('is_volunteer', False):
            return jsonify(format_response(
                message='您不是志愿者，无法使用志愿者配送服务', 
                code=403
            )), 403
    
    merchant = db.merchants.find_one({'_id': ObjectId(expired_food['merchant_id'])})
    
    order = {
        'order_no': generate_order_no(),
        'user_id': user_id,
        'merchant_id': expired_food['merchant_id'],
        'merchant_name': merchant['name'] if merchant else '',
        'order_type': 'expired_food',
        'expired_food_id': expired_food_id,
        'items': [{
            'name': expired_food['name'],
            'price': expired_food['original_price'],
            'quantity': 1
        }],
        'total_amount': expired_food['original_price'],
        'discount_amount': expired_food['original_price'] - expired_food['discounted_price'],
        'final_amount': expired_food['discounted_price'],
        'address': expired_food['address'],
        'latitude': expired_food['latitude'],
        'longitude': expired_food['longitude'],
        'status': 'pending_payment',
        'payment_status': 'unpaid',
        'delivery_type': delivery_type,
        'created_at': datetime.now(timezone.utc),
        'updated_at': datetime.now(timezone.utc)
    }
    
    result = db.orders.insert_one(order)
    order['_id'] = str(result.inserted_id)
    
    db.expired_food.update_one(
        {'_id': ObjectId(expired_food_id)},
        {'$set': {'status': 'reserved', 'updated_at': datetime.now(timezone.utc)}}
    )
    
    return jsonify(format_response(order, '临期食援订单创建成功')), 201

def generate_order_no():
    return f"CF{datetime.now().strftime('%Y%m%d%H%M%S')}{uuid.uuid4().hex[:6].upper()}"

@bp.route('/<order_id>', methods=['GET'])
@jwt_required()
def get_order(order_id):
    current_user = get_jwt_identity()
    
    try:
        order = db.orders.find_one({'_id': ObjectId(order_id)})
    except:
        return jsonify(format_response(message='订单不存在', code=404)), 404
    
    if not order:
        return jsonify(format_response(message='订单不存在', code=404)), 404
    
    if order['user_id'] != current_user:
        merchant = db.merchants.find_one({'user_id': current_user})
        if not merchant or str(merchant['_id']) != order['merchant_id']:
            return jsonify(format_response(message='无权限查看', code=403)), 403
    
    order['_id'] = str(order['_id'])
    return jsonify(format_response(order)), 200

@bp.route('/<order_id>/pay', methods=['POST'])
@jwt_required()
def pay_order(order_id):
    current_user = get_jwt_identity()
    
    try:
        order = db.orders.find_one({'_id': ObjectId(order_id)})
    except:
        return jsonify(format_response(message='订单不存在', code=404)), 404
    
    if not order or order['user_id'] != current_user:
        return jsonify(format_response(message='订单不存在', code=404)), 404
    
    if order['payment_status'] == 'paid':
        return jsonify(format_response(message='订单已支付', code=400)), 400
    
    db.orders.update_one(
        {'_id': ObjectId(order_id)},
        {'$set': {
            'status': 'paid',
            'payment_status': 'paid',
            'paid_at': datetime.now(timezone.utc),
            'updated_at': datetime.now(timezone.utc)
        }}
    )
    
    update_user_points(current_user, order['final_amount'])
    
    update_order_carbon(order)
    
    updated_order = db.orders.find_one({'_id': ObjectId(order_id)})
    updated_order['_id'] = str(updated_order['_id'])
    
    return jsonify(format_response(updated_order, '支付成功')), 200

def update_user_points(user_id, amount):
    points_earned = int(amount)
    db.users.update_one(
        {'_id': ObjectId(user_id)},
        {'$inc': {'points': points_earned}, '$set': {'updated_at': datetime.now(timezone.utc)}}
    )
    
    db.points_history.insert_one({
        'user_id': user_id,
        'points': points_earned,
        'type': 'earn',
        'source': 'order',
        'description': '消费获得积分',
        'created_at': datetime.now(timezone.utc)
    })

def update_order_carbon(order):
    carbon_saved = calculate_carbon_saving(order)
    food_saved = calculate_food_saving(order)
    
    db.orders.update_one(
        {'_id': order['_id']},
        {'$set': {
            'carbon_saved': carbon_saved,
            'food_saved': food_saved
        }}
    )

def calculate_carbon_saving(order):
    base_saving = 0.05
    if order['order_type'] == 'group_buy':
        base_saving *= 2
    elif order['order_type'] == 'expired_food':
        base_saving *= 3
    return round(base_saving, 2)

def calculate_food_saving(order):
    if order['order_type'] == 'expired_food':
        return order.get('total_amount', 0) * 0.5
    return 0

@bp.route('/merchant/orders', methods=['GET'])
@jwt_required()
def get_merchant_orders():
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

@bp.route('/optimize-route', methods=['POST'])
@jwt_required()
def optimize_route():
    current_user = get_jwt_identity()
    data = request.get_json()
    
    if not data or 'locations' not in data:
        return jsonify(format_response(message='缺少位置数据', code=400)), 400
    
    locations = data['locations']
    if not isinstance(locations, list):
        return jsonify(format_response(message='位置数据必须是数组格式', code=400)), 400
    
    if len(locations) < 2:
        return jsonify(format_response({
            'original': locations,
            'optimized': locations,
            'total_distance': 0,
            'segments': []
        }, '位置数量不足，无需优化')), 200
    
    for i, loc in enumerate(locations):
        if 'latitude' not in loc or 'longitude' not in loc:
            return jsonify(format_response(
                message=f'第{i+1}个位置缺少latitude或longitude字段', 
                code=400
            )), 400
        
        try:
            float(loc['latitude'])
            float(loc['longitude'])
        except (TypeError, ValueError):
            return jsonify(format_response(
                message=f'第{i+1}个位置的latitude或longitude不是有效数字', 
                code=400
            )), 400
    
    optimized_result = optimize_delivery_path_with_details(locations)
    
    return jsonify(format_response({
        'original': locations,
        'original_total_distance': optimized_result['original_total_distance'],
        'optimized': optimized_result['optimized_path'],
        'optimized_total_distance': optimized_result['optimized_total_distance'],
        'distance_saved': optimized_result['distance_saved'],
        'segments': optimized_result['segments'],
        'original_indices': optimized_result['original_indices']
    }, '路径优化完成')), 200

def optimize_delivery_path_with_details(locations):
    if len(locations) <= 1:
        return {
            'optimized_path': locations,
            'original_total_distance': 0,
            'optimized_total_distance': 0,
            'distance_saved': 0,
            'segments': [],
            'original_indices': list(range(len(locations)))
        }
    
    original_total = calculate_total_path_distance(locations)
    
    from app.utils.helpers import calculate_distance
    
    optimized = []
    path_indices = []
    segments = []
    remaining = locations.copy()
    remaining_indices = list(range(len(locations)))
    
    start_idx = 0
    current = remaining.pop(start_idx)
    current_original_idx = remaining_indices.pop(start_idx)
    optimized.append(current)
    path_indices.append(current_original_idx)
    
    while remaining:
        nearest_idx = None
        min_dist = float('inf')
        
        for i, loc in enumerate(remaining):
            dist = calculate_distance(
                current['latitude'], current['longitude'],
                loc['latitude'], loc['longitude']
            )
            if dist < min_dist:
                min_dist = dist
                nearest_idx = i
        
        if nearest_idx is not None:
            next_loc = remaining.pop(nearest_idx)
            next_original_idx = remaining_indices.pop(nearest_idx)
            
            segments.append({
                'from': {
                    'index': current_original_idx,
                    'latitude': current['latitude'],
                    'longitude': current['longitude']
                },
                'to': {
                    'index': next_original_idx,
                    'latitude': next_loc['latitude'],
                    'longitude': next_loc['longitude']
                },
                'distance_km': round(min_dist, 4),
                'distance_text': format_distance_text(min_dist)
            })
            
            optimized.append(next_loc)
            path_indices.append(next_original_idx)
            current = next_loc
            current_original_idx = next_original_idx
    
    optimized_total = calculate_total_path_distance(optimized)
    
    return {
        'optimized_path': optimized,
        'original_total_distance': round(original_total, 4),
        'optimized_total_distance': round(optimized_total, 4),
        'distance_saved': round(original_total - optimized_total, 4),
        'segments': segments,
        'original_indices': path_indices
    }

def calculate_total_path_distance(locations):
    if len(locations) <= 1:
        return 0
    
    from app.utils.helpers import calculate_distance
    
    total = 0
    for i in range(len(locations) - 1):
        total += calculate_distance(
            locations[i]['latitude'], locations[i]['longitude'],
            locations[i+1]['latitude'], locations[i+1]['longitude']
        )
    return total

def format_distance_text(distance_km):
    if distance_km < 1:
        return f'{distance_km * 1000:.0f}米'
    else:
        return f'{distance_km:.2f}公里'
