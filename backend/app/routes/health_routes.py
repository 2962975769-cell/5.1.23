from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from bson.objectid import ObjectId
from app import db
from app.utils.helpers import format_response

bp = Blueprint('health', __name__)

class HealthEngine:
    HIGH_SODIUM_THRESHOLD = 600
    HIGH_FAT_THRESHOLD = 20
    HIGH_SUGAR_THRESHOLD = 15
    HIGH_CALORIES_PER_MEAL = 800
    
    @staticmethod
    def should_filter_dish(dish, health_profile):
        if not health_profile:
            return False
        
        restrictions = health_profile.get('restrictions', [])
        nutritional_info = dish.get('nutritional_info', {})
        dish_tags = dish.get('tags', [])
        
        for restriction in restrictions:
            if restriction == 'low_sodium':
                if nutritional_info.get('sodium') and nutritional_info['sodium'] > HealthEngine.HIGH_SODIUM_THRESHOLD:
                    return True, f'钠含量过高({nutritional_info["sodium"]}mg)'
            
            if restriction == 'low_fat':
                if nutritional_info.get('fat') and nutritional_info['fat'] > HealthEngine.HIGH_FAT_THRESHOLD:
                    return True, f'脂肪含量过高({nutritional_info["fat"]}g)'
            
            if restriction == 'low_sugar':
                if nutritional_info.get('sugar') and nutritional_info['sugar'] > HealthEngine.HIGH_SUGAR_THRESHOLD:
                    return True, f'糖分过高({nutritional_info["sugar"]}g)'
            
            if restriction == 'low_calories':
                if nutritional_info.get('calories') and nutritional_info['calories'] > HealthEngine.HIGH_CALORIES_PER_MEAL:
                    return True, f'热量过高({nutritional_info["calories"]}kcal)'
            
            if restriction == 'vegetarian' and '荤菜' in dish_tags:
                return True, '含有肉类成分'
            
            if restriction == 'no_nuts' and '坚果' in dish_tags:
                return True, '含有坚果成分'
            
            if restriction == 'no_dairy' and '乳制品' in dish_tags:
                return True, '含有乳制品成分'
        
        return False, None
    
    @staticmethod
    def filter_dishes(dishes, health_profile):
        if not health_profile or not health_profile.get('restrictions'):
            return dishes, []
        
        filtered = []
        reasons = []
        
        for dish in dishes:
            should_filter, reason = HealthEngine.should_filter_dish(dish, health_profile)
            if should_filter:
                reasons.append({
                    'dish_id': dish.get('_id'),
                    'dish_name': dish.get('name'),
                    'reason': reason
                })
            else:
                filtered.append(dish)
        
        return filtered, reasons
    
    @staticmethod
    def get_health_score(dish, health_profile):
        score = 100
        nutritional_info = dish.get('nutritional_info', {})
        
        if not health_profile:
            return score
        
        restrictions = health_profile.get('restrictions', [])
        
        if 'low_sodium' in restrictions:
            sodium = nutritional_info.get('sodium', 0)
            if sodium > 400:
                score -= min(30, (sodium - 400) / 10)
        
        if 'low_fat' in restrictions:
            fat = nutritional_info.get('fat', 0)
            if fat > 10:
                score -= min(30, (fat - 10) * 2)
        
        if 'low_sugar' in restrictions:
            sugar = nutritional_info.get('sugar', 0)
            if sugar > 10:
                score -= min(30, (sugar - 10) * 2)
        
        if 'low_calories' in restrictions:
            calories = nutritional_info.get('calories', 0)
            if calories > 500:
                score -= min(30, (calories - 500) / 10)
        
        return max(0, score)

@bp.route('/filter-dishes', methods=['POST'])
@jwt_required()
def filter_dishes():
    current_user = get_jwt_identity()
    data = request.get_json()
    
    if not data or 'dish_ids' not in data:
        return jsonify(format_response(message='缺少菜品ID列表', code=400)), 400
    
    user = db.users.find_one({'_id': ObjectId(current_user)})
    if not user:
        return jsonify(format_response(message='用户不存在', code=404)), 404
    
    health_profile = user.get('health_profile')
    if not health_profile or not health_profile.get('restrictions'):
        return jsonify(format_response({
            'filtered': True,
            'message': '未设置健康限制，无需过滤',
            'dishes': data['dish_ids'],
            'filtered_out': []
        })), 200
    
    dishes = []
    for dish_id in data['dish_ids']:
        try:
            dish = db.dishes.find_one({'_id': ObjectId(dish_id)})
            if dish:
                dish['_id'] = str(dish['_id'])
                dishes.append(dish)
        except:
            continue
    
    filtered_dishes, filtered_out = HealthEngine.filter_dishes(dishes, health_profile)
    
    return jsonify(format_response({
        'health_profile': health_profile,
        'passed_dishes': [d['_id'] for d in filtered_dishes],
        'filtered_out': filtered_out,
        'stats': {
            'total': len(dishes),
            'passed': len(filtered_dishes),
            'filtered': len(filtered_out)
        }
    })), 200

@bp.route('/dishes/<dish_id>/health-score', methods=['GET'])
@jwt_required()
def get_dish_health_score(dish_id):
    current_user = get_jwt_identity()
    
    try:
        dish = db.dishes.find_one({'_id': ObjectId(dish_id)})
    except:
        return jsonify(format_response(message='菜品不存在', code=404)), 404
    
    if not dish:
        return jsonify(format_response(message='菜品不存在', code=404)), 404
    
    user = db.users.find_one({'_id': ObjectId(current_user)})
    health_profile = user.get('health_profile') if user else None
    
    score = HealthEngine.get_health_score(dish, health_profile)
    
    return jsonify(format_response({
        'dish_id': dish_id,
        'dish_name': dish.get('name'),
        'health_score': score,
        'nutritional_info': dish.get('nutritional_info', {}),
        'based_on_profile': bool(health_profile)
    })), 200

@bp.route('/recommendations', methods=['GET'])
@jwt_required()
def get_health_recommendations():
    current_user = get_jwt_identity()
    
    user = db.users.find_one({'_id': ObjectId(current_user)})
    if not user:
        return jsonify(format_response(message='用户不存在', code=404)), 404
    
    health_profile = user.get('health_profile')
    if not health_profile:
        return jsonify(format_response({
            'message': '未设置健康档案，请先完善健康信息',
            'recommendations': []
        })), 200
    
    restrictions = health_profile.get('restrictions', [])
    recommendations = []
    
    if 'low_sodium' in restrictions:
        recommendations.append({
            'type': 'nutrition',
            'title': '低钠饮食建议',
            'content': '建议每日钠摄入量不超过2000mg，选择新鲜食材，避免加工食品和酱类调料。',
            'priority': 'high'
        })
    
    if 'low_fat' in restrictions:
        recommendations.append({
            'type': 'nutrition',
            'title': '低脂肪饮食建议',
            'content': '建议选择清蒸、白煮等烹饪方式，避免油炸食品，每日脂肪摄入量控制在总热量的30%以下。',
            'priority': 'high'
        })
    
    if 'low_sugar' in restrictions:
        recommendations.append({
            'type': 'nutrition',
            'title': '低糖饮食建议',
            'content': '建议选择含糖量低的食物，避免甜点和甜饮料，可选择水果作为甜味来源。',
            'priority': 'high'
        })
    
    if 'low_calories' in restrictions:
        recommendations.append({
            'type': 'nutrition',
            'title': '低热量饮食建议',
            'content': '建议每餐热量控制在500-600卡路里，增加蔬菜摄入，选择饱腹感强的食物。',
            'priority': 'medium'
        })
    
    if 'vegetarian' in restrictions:
        recommendations.append({
            'type': 'diet',
            'title': '素食饮食建议',
            'content': '素食者需注意补充蛋白质、铁、维生素B12等营养素，可选择豆制品、坚果、全谷物等食物。',
            'priority': 'medium'
        })
    
    recommendations.append({
        'type': 'general',
        'title': '健康饮食小贴士',
        'content': '建议每日摄入5-7份蔬菜水果，保持饮食多样性，规律用餐，细嚼慢咽。',
        'priority': 'low'
    })
    
    return jsonify(format_response({
        'health_profile': health_profile,
        'recommendations': recommendations
    })), 200

@bp.route('/merchant/<merchant_id>/dishes/filtered', methods=['GET'])
@jwt_required()
def get_filtered_merchant_dishes(merchant_id):
    current_user = get_jwt_identity()
    
    user = db.users.find_one({'_id': ObjectId(current_user)})
    if not user:
        return jsonify(format_response(message='用户不存在', code=404)), 404
    
    health_profile = user.get('health_profile')
    
    try:
        merchant = db.merchants.find_one({'_id': ObjectId(merchant_id)})
    except:
        return jsonify(format_response(message='商家不存在', code=404)), 404
    
    if not merchant:
        return jsonify(format_response(message='商家不存在', code=404)), 404
    
    dishes = list(db.dishes.find({
        'merchant_id': merchant_id,
        'status': 'active'
    }))
    
    for dish in dishes:
        dish['_id'] = str(dish['_id'])
    
    if health_profile and health_profile.get('restrictions'):
        filtered_dishes, filtered_out = HealthEngine.filter_dishes(dishes, health_profile)
        
        for dish in filtered_dishes:
            dish['health_score'] = HealthEngine.get_health_score(dish, health_profile)
        
        return jsonify(format_response({
            'merchant_id': merchant_id,
            'merchant_name': merchant.get('name'),
            'health_profile_applied': True,
            'passed_dishes': filtered_dishes,
            'filtered_out': filtered_out,
            'stats': {
                'total': len(dishes),
                'passed': len(filtered_dishes),
                'filtered': len(filtered_out)
            }
        })), 200
    
    return jsonify(format_response({
        'merchant_id': merchant_id,
        'merchant_name': merchant.get('name'),
        'health_profile_applied': False,
        'message': '未设置健康限制，返回所有菜品',
        'dishes': dishes
    })), 200
