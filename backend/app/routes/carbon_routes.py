from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from bson.objectid import ObjectId
from datetime import datetime, timezone, timedelta
from app import db
from app.utils.helpers import format_response

bp = Blueprint('carbon', __name__)

class CarbonCalculator:
    FOOD_WASTE_CO2_PER_KG = 2.5
    TRANSPORT_CO2_PER_KM = 0.21
    PACKAGING_CO2_PER_ORDER = 0.05
    GROUP_BUY_CO2_SAVING_RATIO = 0.4
    EXPIRED_FOOD_CO2_SAVING_RATIO = 0.8
    
    @staticmethod
    def calculate_order_carbon_saving(order):
        order_type = order.get('order_type', 'normal')
        total_saving = 0.0
        
        if order_type == 'expired_food':
            food_amount = order.get('total_amount', 0)
            food_kg = food_amount / 30
            total_saving += food_kg * CarbonCalculator.FOOD_WASTE_CO2_PER_KG
            total_saving += CarbonCalculator.PACKAGING_CO2_PER_ORDER * CarbonCalculator.EXPIRED_FOOD_CO2_SAVING_RATIO
        
        elif order_type == 'group_buy':
            total_saving += CarbonCalculator.TRANSPORT_CO2_PER_KM * CarbonCalculator.GROUP_BUY_CO2_SAVING_RATIO
            total_saving += CarbonCalculator.PACKAGING_CO2_PER_ORDER * CarbonCalculator.GROUP_BUY_CO2_SAVING_RATIO
        
        else:
            if order.get('delivery_type') == 'self_pickup':
                total_saving += CarbonCalculator.TRANSPORT_CO2_PER_KM * 0.5
        
        return round(total_saving, 4)
    
    @staticmethod
    def calculate_food_saving(order):
        order_type = order.get('order_type', 'normal')
        
        if order_type == 'expired_food':
            food_amount = order.get('total_amount', 0)
            return round(food_amount * 0.5, 2)
        
        return 0.0
    
    @staticmethod
    def format_carbon(co2_kg):
        if co2_kg < 1:
            return f'{co2_kg * 1000:.0f}g CO₂'
        else:
            return f'{co2_kg:.2f}kg CO₂'
    
    @staticmethod
    def get_carbon_equivalent(co2_kg):
        trees = co2_kg / 21.77
        cars = co2_kg / 0.21
        energy = co2_kg / 0.5
        
        return {
            'trees_planted': round(trees, 4),
            'cars_driven_km': round(cars, 2),
            'energy_saved_kwh': round(energy, 2)
        }

@bp.route('/calculate', methods=['POST'])
def calculate_carbon():
    data = request.get_json()
    
    if not data:
        return jsonify(format_response(message='缺少计算数据', code=400)), 400
    
    order_type = data.get('order_type', 'normal')
    total_amount = data.get('total_amount', 0)
    delivery_type = data.get('delivery_type', 'instant')
    distance_km = data.get('distance', 5)
    
    mock_order = {
        'order_type': order_type,
        'total_amount': total_amount,
        'delivery_type': delivery_type,
        'distance': distance_km
    }
    
    carbon_saving = CarbonCalculator.calculate_order_carbon_saving(mock_order)
    food_saving = CarbonCalculator.calculate_food_saving(mock_order)
    equivalent = CarbonCalculator.get_carbon_equivalent(carbon_saving)
    
    return jsonify(format_response({
        'carbon_saving_kg': carbon_saving,
        'carbon_saving_text': CarbonCalculator.format_carbon(carbon_saving),
        'food_saving_rmb': food_saving,
        'food_saving_text': f'约{food_saving}元食材价值',
        'equivalent': equivalent,
        'order_type': order_type,
        'message': get_carbon_message(order_type, carbon_saving)
    })), 200

@bp.route('/order/<order_id>', methods=['GET'])
@jwt_required()
def get_order_carbon(order_id):
    current_user = get_jwt_identity()
    
    try:
        order = db.orders.find_one({'_id': ObjectId(order_id)})
    except:
        return jsonify(format_response(message='订单不存在', code=404)), 404
    
    if not order or order['user_id'] != current_user:
        return jsonify(format_response(message='订单不存在', code=404)), 404
    
    carbon_saving = order.get('carbon_saved', CarbonCalculator.calculate_order_carbon_saving(order))
    food_saving = order.get('food_saved', CarbonCalculator.calculate_food_saving(order))
    equivalent = CarbonCalculator.get_carbon_equivalent(carbon_saving)
    
    return jsonify(format_response({
        'order_id': order_id,
        'order_type': order.get('order_type'),
        'carbon_saving_kg': carbon_saving,
        'carbon_saving_text': CarbonCalculator.format_carbon(carbon_saving),
        'food_saving_rmb': food_saving,
        'food_saving_text': f'约{food_saving}元食材价值',
        'equivalent': equivalent,
        'message': get_carbon_message(order.get('order_type'), carbon_saving)
    })), 200

@bp.route('/user/stats', methods=['GET'])
@jwt_required()
def get_user_carbon_stats():
    current_user = get_jwt_identity()
    
    period = request.args.get('period', 'total')
    start_date = None
    end_date = datetime.now(timezone.utc)
    
    if period == 'week':
        start_date = end_date - timedelta(days=7)
    elif period == 'month':
        start_date = end_date - timedelta(days=30)
    elif period == 'year':
        start_date = end_date - timedelta(days=365)
    
    query = {'user_id': current_user, 'payment_status': 'paid'}
    if start_date:
        query['paid_at'] = {'$gte': start_date, '$lte': end_date}
    
    orders = list(db.orders.find(query))
    
    total_carbon = 0.0
    total_food = 0.0
    order_count = len(orders)
    group_buy_count = 0
    expired_food_count = 0
    
    for order in orders:
        carbon = order.get('carbon_saved', CarbonCalculator.calculate_order_carbon_saving(order))
        food = order.get('food_saved', CarbonCalculator.calculate_food_saving(order))
        total_carbon += carbon
        total_food += food
        
        if order.get('order_type') == 'group_buy':
            group_buy_count += 1
        elif order.get('order_type') == 'expired_food':
            expired_food_count += 1
    
    equivalent = CarbonCalculator.get_carbon_equivalent(total_carbon)
    
    return jsonify(format_response({
        'period': period,
        'stats': {
            'total_orders': order_count,
            'group_buy_orders': group_buy_count,
            'expired_food_orders': expired_food_count,
            'carbon_saved_kg': round(total_carbon, 4),
            'carbon_saved_text': CarbonCalculator.format_carbon(total_carbon),
            'food_saved_rmb': round(total_food, 2),
            'food_saved_text': f'约{round(total_food, 2)}元食材价值',
            'equivalent': equivalent,
            'avg_carbon_per_order': round(total_carbon / order_count, 4) if order_count > 0 else 0
        },
        'achievements': generate_achievements(total_carbon, total_food, order_count, group_buy_count, expired_food_count)
    })), 200

@bp.route('/leaderboard', methods=['GET'])
def get_carbon_leaderboard():
    period = request.args.get('period', 'week')
    limit = int(request.args.get('limit', 10))
    
    end_date = datetime.now(timezone.utc)
    start_date = None
    
    if period == 'week':
        start_date = end_date - timedelta(days=7)
    elif period == 'month':
        start_date = end_date - timedelta(days=30)
    else:
        start_date = end_date - timedelta(days=365)
    
    pipeline = [
        {
            '$match': {
                'payment_status': 'paid',
                'paid_at': {'$gte': start_date, '$lte': end_date}
            }
        },
        {
            '$group': {
                '_id': '$user_id',
                'total_carbon': {'$sum': {'$ifNull': ['$carbon_saved', 0.05]}},
                'total_food': {'$sum': {'$ifNull': ['$food_saved', 0]}},
                'order_count': {'$sum': 1}
            }
        },
        {
            '$sort': {'total_carbon': -1}
        },
        {
            '$limit': limit
        }
    ]
    
    results = list(db.orders.aggregate(pipeline))
    
    leaderboard = []
    for i, result in enumerate(results):
        user = db.users.find_one({'_id': ObjectId(result['_id'])})
        if user:
            leaderboard.append({
                'rank': i + 1,
                'user_id': result['_id'],
                'nickname': user.get('nickname', '匿名用户'),
                'avatar': user.get('avatar', ''),
                'carbon_saved_kg': round(result['total_carbon'], 4),
                'carbon_saved_text': CarbonCalculator.format_carbon(result['total_carbon']),
                'food_saved_rmb': round(result['total_food'], 2),
                'order_count': result['order_count']
            })
    
    return jsonify(format_response({
        'period': period,
        'leaderboard': leaderboard,
        'total_participants': len(leaderboard)
    })), 200

def get_carbon_message(order_type, carbon_saving):
    messages = {
        'group_buy': [
            f'通过拼单减少了{CarbonCalculator.format_carbon(carbon_saving)}碳排放，相当于种植了{round(carbon_saving/21.77, 2)}棵树！',
            f'拼单让配送更高效，节省了{CarbonCalculator.format_carbon(carbon_saving)}，为地球减负！'
        ],
        'expired_food': [
            f'救援临期食品减少了{CarbonCalculator.format_carbon(carbon_saving)}碳排放，让美味不浪费！',
            f'您拯救了一份即将被浪费的美食，减少{CarbonCalculator.format_carbon(carbon_saving)}碳排放！'
        ],
        'normal': [
            f'本次用餐减少了{CarbonCalculator.format_carbon(carbon_saving)}碳排放，继续保持环保习惯！',
        ]
    }
    
    import random
    type_messages = messages.get(order_type, messages['normal'])
    return random.choice(type_messages)

def generate_achievements(total_carbon, total_food, order_count, group_buy_count, expired_food_count):
    achievements = []
    
    if total_carbon >= 1:
        achievements.append({
            'id': 'carbon_1kg',
            'name': '环保先锋',
            'description': '累计减少1kg碳排放',
            'icon': '🌱',
            'achieved': True
        })
    
    if total_carbon >= 10:
        achievements.append({
            'id': 'carbon_10kg',
            'name': '绿色守护者',
            'description': '累计减少10kg碳排放',
            'icon': '🌳',
            'achieved': True
        })
    
    if total_food >= 100:
        achievements.append({
            'id': 'food_100',
            'name': '惜食达人',
            'description': '累计拯救100元食材',
            'icon': '🍱',
            'achieved': True
        })
    
    if group_buy_count >= 10:
        achievements.append({
            'id': 'group_buy_10',
            'name': '拼单达人',
            'description': '参与10次拼单',
            'icon': '👥',
            'achieved': True
        })
    
    if expired_food_count >= 5:
        achievements.append({
            'id': 'expired_food_5',
            'name': '食援先锋',
            'description': '参与5次临期食援',
            'icon': '🦸',
            'achieved': True
        })
    
    if order_count >= 50:
        achievements.append({
            'id': 'order_50',
            'name': '忠实用户',
            'description': '完成50笔订单',
            'icon': '⭐',
            'achieved': True
        })
    
    return achievements
