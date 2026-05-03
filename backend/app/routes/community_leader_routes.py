from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from bson.objectid import ObjectId
from datetime import datetime, timezone, timedelta
from app import db
from app.utils.helpers import format_response

bp = Blueprint('community_leader', __name__)

@bp.route('/apply', methods=['POST'])
@jwt_required()
def apply_community_leader():
    current_user = get_jwt_identity()
    data = request.get_json()
    
    required_fields = ['community_name', 'latitude', 'longitude', 'address', 'reason']
    if not data or not all(field in data for field in required_fields):
        return jsonify(format_response(message='缺少必要申请信息', code=400)), 400
    
    existing_application = db.community_leaders.find_one({'user_id': current_user})
    if existing_application:
        return jsonify(format_response(message='您已提交过团长申请', code=400)), 400
    
    user = db.users.find_one({'_id': ObjectId(current_user)})
    if not user:
        return jsonify(format_response(message='用户不存在', code=404)), 404
    
    application = {
        'user_id': current_user,
        'user_name': user.get('nickname', ''),
        'user_phone': user.get('phone', ''),
        'community_name': data['community_name'],
        'latitude': data['latitude'],
        'longitude': data['longitude'],
        'address': data['address'],
        'reason': data['reason'],
        'experience': data.get('experience', ''),
        'available_time': data.get('available_time', ''),
        'max_daily_deliveries': data.get('max_daily_deliveries', 10),
        'status': 'pending',
        'review_comment': None,
        'reviewed_by': None,
        'reviewed_at': None,
        'created_at': datetime.now(timezone.utc),
        'updated_at': datetime.now(timezone.utc)
    }
    
    result = db.community_leaders.insert_one(application)
    application['_id'] = str(result.inserted_id)
    
    return jsonify(format_response(application, '团长申请已提交，请等待审核')), 201

@bp.route('/applications', methods=['GET'])
@jwt_required()
def get_applications():
    current_user = get_jwt_identity()
    
    user = db.users.find_one({'_id': ObjectId(current_user)})
    if not user or user.get('role') != 'admin':
        return jsonify(format_response(message='无权限访问', code=403)), 403
    
    status = request.args.get('status')
    page = int(request.args.get('page', 1))
    page_size = int(request.args.get('page_size', 20))
    
    query = {}
    if status:
        query['status'] = status
    
    skip = (page - 1) * page_size
    applications = list(db.community_leaders.find(
        query,
        sort=[('created_at', -1)],
        skip=skip,
        limit=page_size
    ))
    
    for app in applications:
        app['_id'] = str(app['_id'])
    
    total = db.community_leaders.count_documents(query)
    
    return jsonify(format_response({
        'applications': applications,
        'pagination': {
            'page': page,
            'page_size': page_size,
            'total': total,
            'total_pages': (total + page_size - 1) // page_size
        }
    })), 200

@bp.route('/applications/<application_id>/review', methods=['POST'])
@jwt_required()
def review_application(application_id):
    current_user = get_jwt_identity()
    
    user = db.users.find_one({'_id': ObjectId(current_user)})
    if not user or user.get('role') != 'admin':
        return jsonify(format_response(message='无权限操作', code=403)), 403
    
    data = request.get_json()
    if not data or 'action' not in data:
        return jsonify(format_response(message='缺少审核操作', code=400)), 400
    
    action = data['action']
    if action not in ['approve', 'reject']:
        return jsonify(format_response(message='无效的审核操作', code=400)), 400
    
    try:
        application = db.community_leaders.find_one({'_id': ObjectId(application_id)})
    except:
        return jsonify(format_response(message='申请不存在', code=404)), 404
    
    if not application:
        return jsonify(format_response(message='申请不存在', code=404)), 404
    
    if application['status'] != 'pending':
        return jsonify(format_response(message='该申请已审核', code=400)), 400
    
    update_data = {
        'status': 'approved' if action == 'approve' else 'rejected',
        'review_comment': data.get('comment', ''),
        'reviewed_by': current_user,
        'reviewed_at': datetime.now(timezone.utc),
        'updated_at': datetime.now(timezone.utc)
    }
    
    db.community_leaders.update_one(
        {'_id': ObjectId(application_id)},
        {'$set': update_data}
    }
    
    if action == 'approve':
        db.users.update_one(
            {'_id': ObjectId(application['user_id'])},
            {'$set': {
                'role': 'community_leader',
                'community_id': str(application['_id']),
                'updated_at': datetime.now(timezone.utc)
            }}
        )
    
    return jsonify(format_response(message=f'申请已{"通过" if action == "approve" else "拒绝"}')), 200

@bp.route('/dashboard', methods=['GET'])
@jwt_required()
def get_leader_dashboard():
    current_user = get_jwt_identity()
    
    leader = db.community_leaders.find_one({'user_id': current_user, 'status': 'approved'})
    if not leader:
        return jsonify(format_response(message='您不是社区团长', code=403)), 403
    
    today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    tomorrow = today + timedelta(days=1)
    
    today_orders = list(db.orders.find({
        'community_leader_id': current_user,
        'created_at': {'$gte': today, '$lt': tomorrow}
    }))
    
    pending_orders = list(db.orders.find({
        'community_leader_id': current_user,
        'status': {'$in': ['paid', 'preparing', 'ready']}
    }))
    
    community_group_buys = list(db.group_buys.find({
        'creator_id': current_user,
        'status': {'$in': ['pending', 'confirmed']},
        'expires_at': {'$gt': datetime.now(timezone.utc)}
    }))
    
    for gb in community_group_buys:
        gb['_id'] = str(gb['_id'])
    
    stats = {
        'today_orders_count': len(today_orders),
        'pending_orders_count': len(pending_orders),
        'active_group_buys': len(community_group_buys),
        'community_name': leader.get('community_name'),
        'max_daily_deliveries': leader.get('max_daily_deliveries', 10)
    }
    
    return jsonify(format_response({
        'stats': stats,
        'pending_orders': [{'_id': str(o['_id']), 'order_no': o.get('order_no'), 'status': o.get('status')} for o in pending_orders],
        'active_group_buys': community_group_buys
    })), 200

@bp.route('/orders/assign', methods=['POST'])
@jwt_required()
def assign_order_to_leader():
    current_user = get_jwt_identity()
    data = request.get_json()
    
    leader = db.community_leaders.find_one({'user_id': current_user, 'status': 'approved'})
    if not leader:
        return jsonify(format_response(message='您不是社区团长', code=403)), 403
    
    if not data or 'order_ids' not in data:
        return jsonify(format_response(message='缺少订单ID', code=400)), 400
    
    order_ids = data['order_ids']
    success_count = 0
    
    for order_id in order_ids:
        try:
            order = db.orders.find_one({'_id': ObjectId(order_id)})
            if order and not order.get('community_leader_id'):
                db.orders.update_one(
                    {'_id': ObjectId(order_id)},
                    {'$set': {
                        'community_leader_id': current_user,
                        'delivery_type': 'community_delivery',
                        'updated_at': datetime.now(timezone.utc)
                    }}
                )
                success_count += 1
        except:
            continue
    
    return jsonify(format_response({
        'assigned_count': success_count,
        'total_count': len(order_ids)
    }, f'成功分配{success_count}个订单')), 200

@bp.route('/orders/<order_id>/update-status', methods=['POST'])
@jwt_required()
def update_order_status_by_leader(order_id):
    current_user = get_jwt_identity()
    data = request.get_json()
    
    leader = db.community_leaders.find_one({'user_id': current_user, 'status': 'approved'})
    if not leader:
        return jsonify(format_response(message='您不是社区团长', code=403)), 403
    
    if not data or 'status' not in data:
        return jsonify(format_response(message='缺少状态参数', code=400)), 400
    
    new_status = data['status']
    allowed_statuses = ['preparing', 'ready', 'in_delivery', 'delivered']
    
    if new_status not in allowed_statuses:
        return jsonify(format_response(message='无效的订单状态', code=400)), 400
    
    try:
        order = db.orders.find_one({'_id': ObjectId(order_id)})
    except:
        return jsonify(format_response(message='订单不存在', code=404)), 404
    
    if not order:
        return jsonify(format_response(message='订单不存在', code=404)), 404
    
    if order.get('community_leader_id') != current_user:
        return jsonify(format_response(message='该订单不属于您管理', code=403)), 403
    
    db.orders.update_one(
        {'_id': ObjectId(order_id)},
        {'$set': {
            'status': new_status,
            'updated_at': datetime.now(timezone.utc)
        }}
    )
    
    return jsonify(format_response(message=f'订单状态已更新为{new_status}')), 200

@bp.route('/community/group-buys', methods=['POST'])
@jwt_required()
def create_community_group_buy():
    current_user = get_jwt_identity()
    data = request.get_json()
    
    leader = db.community_leaders.find_one({'user_id': current_user, 'status': 'approved'})
    if not leader:
        return jsonify(format_response(message='您不是社区团长', code=403)), 403
    
    required_fields = ['merchant_id', 'dish_ids', 'pickup_time']
    if not data or not all(field in data for field in required_fields):
        return jsonify(format_response(message='缺少必要信息', code=400)), 400
    
    data['latitude'] = leader['latitude']
    data['longitude'] = leader['longitude']
    data['pickup_location'] = leader['address']
    data['is_community_organized'] = True
    
    from app.routes.group_buy_routes import create_group_buy as create_gb
    
    return create_gb()

@bp.route('/stats', methods=['GET'])
@jwt_required()
def get_leader_stats():
    current_user = get_jwt_identity()
    
    leader = db.community_leaders.find_one({'user_id': current_user, 'status': 'approved'})
    if not leader:
        return jsonify(format_response(message='您不是社区团长', code=403)), 403
    
    period = request.args.get('period', 'month')
    end_date = datetime.now(timezone.utc)
    
    if period == 'week':
        start_date = end_date - timedelta(days=7)
    elif period == 'month':
        start_date = end_date - timedelta(days=30)
    else:
        start_date = end_date - timedelta(days=365)
    
    orders = list(db.orders.find({
        'community_leader_id': current_user,
        'created_at': {'$gte': start_date, '$lte': end_date}
    }))
    
    group_buys = list(db.group_buys.find({
        'creator_id': current_user,
        'created_at': {'$gte': start_date, '$lte': end_date}
    }))
    
    total_revenue = sum(o.get('final_amount', 0) for o in orders if o.get('payment_status') == 'paid')
    
    return jsonify(format_response({
        'period': period,
        'stats': {
            'total_orders': len(orders),
            'total_group_buys': len(group_buys),
            'total_revenue': round(total_revenue, 2),
            'avg_orders_per_day': round(len(orders) / 30, 1) if period == 'month' else round(len(orders) / 7, 1)
        }
    })), 200
