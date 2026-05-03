from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from bson.objectid import ObjectId
from datetime import datetime, timezone
from app import db
from app.utils.helpers import format_response, is_within_radius

bp = Blueprint('merchants', __name__)

@bp.route('/register', methods=['POST'])
@jwt_required()
def register_merchant():
    current_user = get_jwt_identity()
    data = request.get_json()
    
    required_fields = ['name', 'business_license', 'latitude', 'longitude', 'address']
    if not data or not all(field in data for field in required_fields):
        return jsonify(format_response(message='缺少必要信息', code=400)), 400
    
    existing = db.merchants.find_one({'user_id': current_user})
    if existing:
        return jsonify(format_response(message='您已注册商家', code=400)), 400
    
    merchant = {
        'user_id': current_user,
        'name': data['name'],
        'business_license': data['business_license'],
        'latitude': data['latitude'],
        'longitude': data['longitude'],
        'address': data['address'],
        'description': data.get('description', ''),
        'avatar': data.get('avatar', ''),
        'categories': data.get('categories', []),
        'rating': 0,
        'order_count': 0,
        'is_verified': False,
        'status': 'pending',
        'created_at': datetime.now(timezone.utc),
        'updated_at': datetime.now(timezone.utc)
    }
    
    result = db.merchants.insert_one(merchant)
    merchant['_id'] = str(result.inserted_id)
    
    db.users.update_one(
        {'_id': ObjectId(current_user)},
        {'$set': {'role': 'merchant', 'updated_at': datetime.now(timezone.utc)}}
    )
    
    return jsonify(format_response(merchant, '商家注册成功，等待审核')), 201

@bp.route('/nearby', methods=['GET'])
def get_nearby_merchants():
    try:
        lat = float(request.args.get('latitude'))
        lon = float(request.args.get('longitude'))
    except (TypeError, ValueError):
        return jsonify(format_response(message='经纬度参数错误', code=400)), 400
    
    page = int(request.args.get('page', 1))
    page_size = int(request.args.get('page_size', 20))
    category = request.args.get('category')
    
    query = {'status': 'active', 'is_verified': True}
    if category:
        query['categories'] = category
    
    all_merchants = list(db.merchants.find(query))
    nearby_merchants = []
    
    for merchant in all_merchants:
        if is_within_radius(lat, lon, merchant['latitude'], merchant['longitude']):
            merchant['_id'] = str(merchant['_id'])
            nearby_merchants.append(merchant)
    
    start = (page - 1) * page_size
    end = start + page_size
    paginated = nearby_merchants[start:end]
    
    return jsonify(format_response({
        'merchants': paginated,
        'pagination': {
            'page': page,
            'page_size': page_size,
            'total': len(nearby_merchants),
            'total_pages': (len(nearby_merchants) + page_size - 1) // page_size
        }
    })), 200

@bp.route('/<merchant_id>', methods=['GET'])
def get_merchant(merchant_id):
    try:
        merchant = db.merchants.find_one({'_id': ObjectId(merchant_id)})
    except:
        return jsonify(format_response(message='商家不存在', code=404)), 404
    
    if not merchant:
        return jsonify(format_response(message='商家不存在', code=404)), 404
    
    merchant['_id'] = str(merchant['_id'])
    
    dishes = list(db.dishes.find({
        'merchant_id': merchant_id,
        'status': 'active'
    }))
    
    for dish in dishes:
        dish['_id'] = str(dish['_id'])
        dish['merchant_id'] = str(dish['merchant_id'])
    
    merchant['dishes'] = dishes
    
    return jsonify(format_response(merchant)), 200

@bp.route('/<merchant_id>', methods=['PUT'])
@jwt_required()
def update_merchant(merchant_id):
    current_user = get_jwt_identity()
    
    merchant = db.merchants.find_one({'_id': ObjectId(merchant_id)})
    if not merchant:
        return jsonify(format_response(message='商家不存在', code=404)), 404
    
    if merchant['user_id'] != current_user:
        return jsonify(format_response(message='无权限修改', code=403)), 403
    
    data = request.get_json()
    allowed_fields = ['name', 'description', 'avatar', 'categories', 'address', 'latitude', 'longitude']
    update_data = {k: v for k, v in data.items() if k in allowed_fields}
    update_data['updated_at'] = datetime.now(timezone.utc)
    
    db.merchants.update_one(
        {'_id': ObjectId(merchant_id)},
        {'$set': update_data}
    )
    
    updated = db.merchants.find_one({'_id': ObjectId(merchant_id)})
    updated['_id'] = str(updated['_id'])
    
    return jsonify(format_response(updated, '更新成功')), 200

@bp.route('/<merchant_id>/dishes', methods=['POST'])
@jwt_required()
def add_dish(merchant_id):
    current_user = get_jwt_identity()
    
    merchant = db.merchants.find_one({'_id': ObjectId(merchant_id)})
    if not merchant or merchant['user_id'] != current_user:
        return jsonify(format_response(message='无权限操作', code=403)), 403
    
    data = request.get_json()
    required_fields = ['name', 'price', 'description']
    if not data or not all(field in data for field in required_fields):
        return jsonify(format_response(message='缺少必要信息', code=400)), 400
    
    dish = {
        'merchant_id': merchant_id,
        'name': data['name'],
        'price': float(data['price']),
        'original_price': float(data.get('original_price', data['price'])),
        'description': data.get('description', ''),
        'image': data.get('image', ''),
        'category': data.get('category', ''),
        'tags': data.get('tags', []),
        'nutritional_info': {
            'calories': data.get('nutritional_info', {}).get('calories'),
            'fat': data.get('nutritional_info', {}).get('fat'),
            'carbohydrates': data.get('nutritional_info', {}).get('carbohydrates'),
            'protein': data.get('nutritional_info', {}).get('protein'),
            'sodium': data.get('nutritional_info', {}).get('sodium'),
            'sugar': data.get('nutritional_info', {}).get('sugar')
        },
        'stock': int(data.get('stock', -1)),
        'sales_count': 0,
        'rating': 0,
        'status': data.get('status', 'active'),
        'created_at': datetime.now(timezone.utc),
        'updated_at': datetime.now(timezone.utc)
    }
    
    result = db.dishes.insert_one(dish)
    dish['_id'] = str(result.inserted_id)
    
    return jsonify(format_response(dish, '菜品添加成功')), 201

@bp.route('/<merchant_id>/dishes/<dish_id>', methods=['PUT'])
@jwt_required()
def update_dish(merchant_id, dish_id):
    current_user = get_jwt_identity()
    
    merchant = db.merchants.find_one({'_id': ObjectId(merchant_id)})
    if not merchant or merchant['user_id'] != current_user:
        return jsonify(format_response(message='无权限操作', code=403)), 403
    
    dish = db.dishes.find_one({'_id': ObjectId(dish_id), 'merchant_id': merchant_id})
    if not dish:
        return jsonify(format_response(message='菜品不存在', code=404)), 404
    
    data = request.get_json()
    allowed_fields = ['name', 'price', 'original_price', 'description', 'image', 
                       'category', 'tags', 'nutritional_info', 'stock', 'status']
    update_data = {k: v for k, v in data.items() if k in allowed_fields}
    update_data['updated_at'] = datetime.now(timezone.utc)
    
    db.dishes.update_one(
        {'_id': ObjectId(dish_id)},
        {'$set': update_data}
    )
    
    updated = db.dishes.find_one({'_id': ObjectId(dish_id)})
    updated['_id'] = str(updated['_id'])
    
    return jsonify(format_response(updated, '菜品更新成功')), 200

@bp.route('/<merchant_id>/dishes/<dish_id>', methods=['DELETE'])
@jwt_required()
def delete_dish(merchant_id, dish_id):
    current_user = get_jwt_identity()
    
    merchant = db.merchants.find_one({'_id': ObjectId(merchant_id)})
    if not merchant or merchant['user_id'] != current_user:
        return jsonify(format_response(message='无权限操作', code=403)), 403
    
    result = db.dishes.delete_one({'_id': ObjectId(dish_id), 'merchant_id': merchant_id})
    
    if result.deleted_count == 0:
        return jsonify(format_response(message='菜品不存在', code=404)), 404
    
    return jsonify(format_response(message='菜品删除成功')), 200
