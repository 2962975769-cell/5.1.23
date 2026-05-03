from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
import requests
from datetime import datetime, timezone
from bson.objectid import ObjectId
from app import db, redis_client
from app.utils.helpers import format_response

bp = Blueprint('amap', __name__)

REDIS_AMAP_CACHE_PREFIX = 'amap:geocode:'
REDIS_AMAP_CACHE_EXPIRE = 86400

@bp.route('/geocode', methods=['GET'])
def geocode():
    address = request.args.get('address')
    city = request.args.get('city')
    
    if not address:
        return jsonify(format_response(message='缺少地址参数', code=400)), 400
    
    cache_key = f"{REDIS_AMAP_CACHE_PREFIX}{address}:{city or ''}"
    cached = redis_client.get(cache_key)
    
    if cached:
        import json
        return jsonify(format_response(json.loads(cached))), 200
    
    amap_key = current_app.config['AMAP_KEY']
    if not amap_key:
        return jsonify(format_response(message='地图服务未配置', code=500)), 500
    
    url = 'https://restapi.amap.com/v3/geocode/geo'
    params = {
        'key': amap_key,
        'address': address,
        'output': 'json'
    }
    if city:
        params['city'] = city
    
    try:
        response = requests.get(url, params=params, timeout=10)
        data = response.json()
        
        if data.get('status') == '1' and data.get('geocodes'):
            geocode = data['geocodes'][0]
            location = geocode.get('location', '').split(',')
            
            result = {
                'formatted_address': geocode.get('formatted_address'),
                'province': geocode.get('province'),
                'city': geocode.get('city'),
                'district': geocode.get('district'),
                'longitude': float(location[0]) if location else None,
                'latitude': float(location[1]) if len(location) > 1 else None
            }
            
            import json
            redis_client.setex(cache_key, REDIS_AMAP_CACHE_EXPIRE, json.dumps(result))
            
            return jsonify(format_response(result)), 200
        else:
            return jsonify(format_response(message='无法解析地址', code=404)), 404
    
    except requests.exceptions.RequestException as e:
        return jsonify(format_response(message=f'地图服务请求失败: {str(e)}', code=500)), 500

@bp.route('/reverse-geocode', methods=['GET'])
def reverse_geocode():
    try:
        lat = float(request.args.get('latitude'))
        lon = float(request.args.get('longitude'))
    except (TypeError, ValueError):
        return jsonify(format_response(message='经纬度参数错误', code=400)), 400
    
    cache_key = f"{REDIS_AMAP_CACHE_PREFIX}reverse:{lon},{lat}"
    cached = redis_client.get(cache_key)
    
    if cached:
        import json
        return jsonify(format_response(json.loads(cached))), 200
    
    amap_key = current_app.config['AMAP_KEY']
    if not amap_key:
        return jsonify(format_response(message='地图服务未配置', code=500)), 500
    
    url = 'https://restapi.amap.com/v3/geocode/regeo'
    params = {
        'key': amap_key,
        'location': f'{lon},{lat}',
        'output': 'json',
        'extensions': 'base'
    }
    
    try:
        response = requests.get(url, params=params, timeout=10)
        data = response.json()
        
        if data.get('status') == '1' and data.get('regeocode'):
            regeocode = data['regeocode']
            address_component = regeocode.get('addressComponent', {})
            
            result = {
                'formatted_address': regeocode.get('formatted_address'),
                'province': address_component.get('province'),
                'city': address_component.get('city'),
                'district': address_component.get('district'),
                'township': address_component.get('township'),
                'street': address_component.get('streetNumber', {}).get('street'),
                'neighborhood': address_component.get('neighborhood', {}).get('name')
            }
            
            import json
            redis_client.setex(cache_key, REDIS_AMAP_CACHE_EXPIRE, json.dumps(result))
            
            return jsonify(format_response(result)), 200
        else:
            return jsonify(format_response(message='无法解析坐标', code=404)), 404
    
    except requests.exceptions.RequestException as e:
        return jsonify(format_response(message=f'地图服务请求失败: {str(e)}', code=500)), 500

@bp.route('/heatmap', methods=['GET'])
def get_heatmap():
    try:
        lat = float(request.args.get('latitude'))
        lon = float(request.args.get('longitude'))
    except (TypeError, ValueError):
        return jsonify(format_response(message='经纬度参数错误', code=400)), 400
    
    radius = float(request.args.get('radius', current_app.config['RADIUS_LIMIT']))
    data_type = request.args.get('type', 'group_buys')
    
    heatmap_data = []
    
    if data_type == 'group_buys':
        active_group_buys = list(db.group_buys.find({
            'status': {'$in': ['pending', 'confirmed']},
            'expires_at': {'$gt': datetime.now(timezone.utc)}
        }))
        
        for gb in active_group_buys:
            from app.utils.helpers import calculate_distance
            if calculate_distance(lat, lon, gb['latitude'], gb['longitude']) <= radius:
                heatmap_data.append({
                    'longitude': gb['longitude'],
                    'latitude': gb['latitude'],
                    'count': gb.get('current_members', 1),
                    'type': 'group_buy',
                    'merchant_name': gb.get('merchant_name'),
                    'status': gb.get('status')
                })
    
    elif data_type == 'merchants':
        merchants = list(db.merchants.find({
            'status': 'active',
            'is_verified': True
        }))
        
        for merchant in merchants:
            from app.utils.helpers import calculate_distance
            if calculate_distance(lat, lon, merchant['latitude'], merchant['longitude']) <= radius:
                heatmap_data.append({
                    'longitude': merchant['longitude'],
                    'latitude': merchant['latitude'],
                    'count': merchant.get('order_count', 0) or 1,
                    'type': 'merchant',
                    'merchant_name': merchant.get('name'),
                    'rating': merchant.get('rating')
                })
    
    elif data_type == 'expired_food':
        expired_foods = list(db.expired_food.find({
            'status': 'available',
            'expire_time': {'$gt': datetime.now(timezone.utc)}
        }))
        
        for food in expired_foods:
            from app.utils.helpers import calculate_distance
            if calculate_distance(lat, lon, food['latitude'], food['longitude']) <= radius:
                heatmap_data.append({
                    'longitude': food['longitude'],
                    'latitude': food['latitude'],
                    'count': food.get('quantity', 1),
                    'type': 'expired_food',
                    'food_name': food.get('name'),
                    'discounted_price': food.get('discounted_price')
                })
    
    return jsonify(format_response({
        'center': {'latitude': lat, 'longitude': lon},
        'radius': radius,
        'data_type': data_type,
        'heatmap_data': heatmap_data,
        'total_points': len(heatmap_data)
    })), 200

@bp.route('/distance', methods=['GET'])
def get_distance():
    try:
        origins = request.args.get('origins')
        destination = request.args.get('destination')
        
        if not origins or not destination:
            return jsonify(format_response(message='缺少位置参数', code=400)), 400
        
        amap_key = current_app.config['AMAP_KEY']
        if not amap_key:
            return jsonify(format_response(message='地图服务未配置', code=500)), 500
        
        url = 'https://restapi.amap.com/v3/distance'
        params = {
            'key': amap_key,
            'origins': origins,
            'destination': destination,
            'type': '1'
        }
        
        response = requests.get(url, params=params, timeout=10)
        data = response.json()
        
        if data.get('status') == '1' and data.get('results'):
            results = []
            for result in data['results']:
                results.append({
                    'distance': int(result.get('distance', 0)),
                    'distance_text': format_distance(int(result.get('distance', 0))),
                    'duration': int(result.get('duration', 0)),
                    'duration_text': format_duration(int(result.get('duration', 0)))
                })
            
            return jsonify(format_response({
                'origins': origins,
                'destination': destination,
                'results': results
            })), 200
        else:
            return jsonify(format_response(message='无法计算距离', code=400)), 400
    
    except requests.exceptions.RequestException as e:
        return jsonify(format_response(message=f'地图服务请求失败: {str(e)}', code=500)), 500

@bp.route('/walking-route', methods=['GET'])
def get_walking_route():
    try:
        origin = request.args.get('origin')
        destination = request.args.get('destination')
        
        if not origin or not destination:
            return jsonify(format_response(message='缺少位置参数', code=400)), 400
        
        amap_key = current_app.config['AMAP_KEY']
        if not amap_key:
            return jsonify(format_response(message='地图服务未配置', code=500)), 500
        
        url = 'https://restapi.amap.com/v3/direction/walking'
        params = {
            'key': amap_key,
            'origin': origin,
            'destination': destination
        }
        
        response = requests.get(url, params=params, timeout=10)
        data = response.json()
        
        if data.get('status') == '1' and data.get('route') and data['route'].get('paths'):
            path = data['route']['paths'][0]
            
            result = {
                'distance': int(path.get('distance', 0)),
                'distance_text': format_distance(int(path.get('distance', 0))),
                'duration': int(path.get('duration', 0)),
                'duration_text': format_duration(int(path.get('duration', 0))),
                'steps': []
            }
            
            for step in path.get('steps', []):
                result['steps'].append({
                    'instruction': step.get('instruction'),
                    'orientation': step.get('orientation'),
                    'road': step.get('road'),
                    'distance': int(step.get('distance', 0)),
                    'duration': int(step.get('duration', 0)),
                    'polyline': step.get('polyline')
                })
            
            return jsonify(format_response(result)), 200
        else:
            return jsonify(format_response(message='无法规划路线', code=400)), 400
    
    except requests.exceptions.RequestException as e:
        return jsonify(format_response(message=f'地图服务请求失败: {str(e)}', code=500)), 500

def format_distance(meters):
    if meters < 1000:
        return f'{meters}米'
    else:
        return f'{meters / 1000:.1f}公里'

def format_duration(seconds):
    if seconds < 60:
        return f'{seconds}秒'
    elif seconds < 3600:
        return f'{seconds // 60}分钟'
    else:
        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        return f'{hours}小时{minutes}分钟'
