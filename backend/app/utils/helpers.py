import json
from datetime import datetime, timezone
from bson import ObjectId
from geopy.distance import geodesic
from flask import current_app

class JSONEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, ObjectId):
            return str(obj)
        if isinstance(obj, datetime):
            return obj.isoformat()
        return super().default(obj)

def format_response(data=None, message='success', code=200):
    return {
        'code': code,
        'message': message,
        'data': data,
        'timestamp': datetime.now(timezone.utc).isoformat()
    }

def calculate_distance(lat1, lon1, lat2, lon2):
    location1 = (lat1, lon1)
    location2 = (lat2, lon2)
    return geodesic(location1, location2).km

def is_within_radius(lat1, lon1, lat2, lon2, radius_km=None):
    if radius_km is None:
        radius_km = current_app.config['RADIUS_LIMIT']
    distance = calculate_distance(lat1, lon1, lat2, lon2)
    return distance <= radius_km

def generate_group_buy_code():
    import random
    import string
    chars = string.ascii_uppercase + string.digits
    return ''.join(random.choice(chars) for _ in range(6))

def calculate_discount_amount(original_price, discount_rate):
    return original_price * discount_rate

def calculate_volunteer_points(distance_km, base_points=None):
    if base_points is None:
        base_points = current_app.config['VOLUNTEER_POINTS_PER_DELIVERY']
    return int(base_points + (distance_km * 2))

def optimize_delivery_path(locations):
    if not locations or len(locations) <= 1:
        return locations
    
    optimized = []
    current = locations[0]
    remaining = locations[1:]
    
    while remaining:
        nearest = None
        min_distance = float('inf')
        
        for loc in remaining:
            dist = calculate_distance(
                current['latitude'], current['longitude'],
                loc['latitude'], loc['longitude']
            )
            if dist < min_distance:
                min_distance = dist
                nearest = loc
        
        optimized.append(nearest)
        remaining.remove(nearest)
        current = nearest
    
    return [locations[0]] + optimized
