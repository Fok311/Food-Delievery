# import eventlet
# eventlet.monkey_patch()

# from flask import Flask, jsonify, request
# from flask_sqlalchemy import SQLAlchemy
# from datetime import datetime, timedelta
# from flask_swagger_ui import get_swaggerui_blueprint
# from swagger import create_swagger_blueprint
# from time import sleep
# import threading
# from flask_cors import CORS
# import random
# import jwt # type: ignore
# from flask_socketio import SocketIO
# from engineio.payload import Payload


# app = Flask(__name__)
# app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql://postgres:123123@localhost/Food Delievery'
# app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
# db = SQLAlchemy(app)

# CORS(app, resources={
#     r"/*": {
#         "origins": ["http://localhost:8080"],
#         "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
#         "allow_headers": ["Content-Type", "Authorization"]
#     }
# })


# # Initialize SocketIO after Flask app
# socketio = SocketIO(app, 
#                    cors_allowed_origins="http://localhost:8080",
#                    async_mode='eventlet')

# # Store active connections
# active_connections = {}
# app.config['SECRET_KEY'] = 'qwsdcvbnjytrdcvbnjuytrfdcvbnjuytrd'

# SWAGGER_URL = '/docs'  
# API_URL = '/static/swagger.json' 

# swaggerui_blueprint = get_swaggerui_blueprint(
#     SWAGGER_URL,
#     API_URL,
#     config={'app_name': "Food Delivery API"}
# )

# swagger_blueprint = create_swagger_blueprint()

# app.register_blueprint(swaggerui_blueprint, url_prefix=SWAGGER_URL)
# app.register_blueprint(swagger_blueprint)


# # User model 
# class User(db.Model):
#     __tablename__ = 'users'
#     id = db.Column(db.Integer, primary_key=True)
#     name = db.Column(db.String(100))
#     email = db.Column(db.String(100))
#     password = db.Column(db.String(200))
#     role = db.Column(db.String(50))
#     phone = db.Column(db.String(15))

# # Restaurant model
# class Restaurant(db.Model):
#     __tablename__ = 'restaurant'
#     id = db.Column(db.Integer, primary_key=True)
#     name = db.Column(db.String(100))
#     address = db.Column(db.Text)
#     phone = db.Column(db.String(15))

# # MenuItem model
# class MenuItem(db.Model):
#     __tablename__ = 'menu_items'
#     id = db.Column(db.Integer, primary_key=True)
#     restaurant_id = db.Column(db.Integer, db.ForeignKey('restaurant.id'))
#     name = db.Column(db.String(100))
#     price = db.Column(db.String(255)) 
#     description = db.Column(db.Text)

# # Order model
# class Order(db.Model): 
#     __tablename__ = 'orders' 
#     id = db.Column(db.Integer, primary_key=True)
#     user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
#     restaurant_id = db.Column(db.Integer, db.ForeignKey('restaurant.id'))
#     status = db.Column(db.String(255), default="pending") 
#     total_amount = db.Column(db.String(255))
#     order_date = db.Column(db.DateTime, default=datetime.utcnow)

# # OrderDetail model
# class OrderDetail(db.Model):
#     __tablename__ = 'order_details' 
#     id = db.Column(db.Integer, primary_key=True)
#     order_id = db.Column(db.Integer, db.ForeignKey('orders.id'))  
#     menu_item_id = db.Column(db.Integer, db.ForeignKey('menu_items.id'))
#     quantity = db.Column(db.Integer)
#     price = db.Column(db.String(255))


# # Modified order status update function
# def update_status_after_delay(order_id):
#     with app.app_context():
#         sleep(10)
#         order = Order.query.get(order_id)
#         if order and order.status == 'confirmed':
#             order.status = 'preparing'
#             db.session.commit()
            
#             # Emit status update
#             if order.user_id in active_connections:
#                 socketio.emit('message', {
#                     'type': 'order_update',
#                     'data': {
#                         'order_id': order.id,
#                         'status': 'preparing',
#                         'timestamp': datetime.utcnow().isoformat(),
#                         'message': f"Order #{order.id} is now being prepared"
#                     }
#                 }, room=active_connections[order.user_id])

# def update_status_after_delays(order_id):
#     with app.app_context():
#         sleep(3)
#         order = Order.query.get(order_id)
#         if order and order.status == 'on_way':
#             order.status = 'delivered'
#             db.session.commit()
            
#             # Emit status update
#             if order.user_id in active_connections:
#                 socketio.emit('message', {
#                     'type': 'order_update',
#                     'data': {
#                         'order_id': order.id,
#                         'status': 'delivered',
#                         'timestamp': datetime.utcnow().isoformat(),
#                         'message': f"Order #{order.id} has been delivered"
#                     }
#                 }, room=active_connections[order.user_id])


# # Your existing routes with WebSocket integration
# @app.route('/login', methods=['POST'])
# def login():
#     data = request.get_json()
    
#     if not data or not data.get('email') or not data.get('password'):
#         return jsonify({"error": "Email and password are required"}), 400
    
#     user = User.query.filter_by(email=data.get('email')).first()
    
#     if not user or user.password != data.get('password'):
#         return jsonify({"error": "Invalid credentials"}), 401
    
#     token = jwt.encode({
#         'user_id': user.id,
#         'exp': datetime.utcnow() + timedelta(hours=24)
#     }, app.config['SECRET_KEY'], algorithm='HS256')
    
#     return jsonify({
#         'message': 'Login successful',
#         'user': {
#             'id': user.id,
#             'name': user.name,
#             'email': user.email,
#             'role': user.role
#         },
#         'token': token
#     }), 200

# @app.route('/orders/<int:id>/status', methods=['PUT'])
# def update_order_status(id):
#     data = request.get_json()
#     new_status = data.get('status')

#     if new_status not in ['pending', 'confirmed', 'delivered', "preparing", "on_way"]:
#         return jsonify({"error": "Invalid status"}), 400

#     order = Order.query.get(id)
#     if not order:
#         return jsonify({"error": "Order not found"}), 404

#     order.status = new_status
#     db.session.commit()

#     # Emit status update
#     if order.user_id in active_connections:
#         socketio.emit('message', {
#             'type': 'order_update',
#             'data': {
#                 'order_id': order.id,
#                 'status': new_status,
#                 'timestamp': datetime.utcnow().isoformat(),
#                 'message': f"Order #{order.id} status changed to {new_status}"
#             }
#         }, room=active_connections[order.user_id])

#     if new_status == 'confirmed':
#         threading.Thread(target=update_status_after_delay, args=(order.id,)).start()

#     if new_status == 'on_way':
#         threading.Thread(target=update_status_after_delays, args=(order.id,)).start()

#     return jsonify({
#         "message": f"Order status updated to {new_status}",
#         "order_id": order.id,
#         "status": order.status
#     })

# @app.route('/restaurants', methods=['GET'])
# def get_restaurants():
#     try:
#         restaurants = Restaurant.query.all()
#         return jsonify([{
#             'id': restaurant.id,
#             'name': restaurant.name,
#             'address': restaurant.address,
#             'phone': restaurant.phone,
#             'coverImage': '/placeholder-restaurant.jpg'  
#         } for restaurant in restaurants])
#     except Exception as e:
#         return jsonify({"error": str(e)}), 500

# @app.route('/restaurants/<int:restaurant_id>', methods=['GET'])
# def get_restaurant(restaurant_id):
#     try:
#         restaurant = Restaurant.query.get(restaurant_id)
#         if not restaurant:
#             return jsonify({"error": "Restaurant not found"}), 404
            
#         return jsonify({
#             'id': restaurant.id,
#             'name': restaurant.name,
#             'address': restaurant.address,
#             'phone': restaurant.phone
#         })
#     except Exception as e:
#         return jsonify({"error": str(e)}), 500

# @app.route('/restaurants/<int:restaurant_id>/menu', methods=['GET'])
# def get_restaurant_menu(restaurant_id):
#     try:
#         menu_items = MenuItem.query.filter_by(restaurant_id=restaurant_id).all()
#         return jsonify([{
#             'id': item.id,
#             'name': item.name,
#             'price': item.price,
#             'description': item.description
#         } for item in menu_items])
#     except Exception as e:
#         return jsonify({"error": str(e)}), 500

# @app.route('/users', methods=['GET'])
# def get_users():
#     try:
#         users = User.query.all()
#         return jsonify([{
#             'id': user.id,
#             'name': user.name,
#             'email': user.email,
#             'role': user.role,
#             'phone': user.phone
#         } for user in users])
#     except Exception as e:
#         return jsonify({"error": str(e)}), 500
    
# # WebSocket event handlers
# @socketio.on('connect')
# def handle_connect():
#     try:
#         token = request.args.get('token')
#         if token:
#             decoded = jwt.decode(token, app.config['SECRET_KEY'], algorithms=['HS256'])
#             user_id = decoded['user_id']
#             active_connections[user_id] = request.sid
#             socketio.emit('connection_established', {
#                 'status': 'connected',
#                 'user_id': user_id
#             }, room=request.sid)
#     except Exception as e:
#         socketio.emit('error', {'message': str(e)}, room=request.sid)

# @socketio.on('disconnect')
# def handle_disconnect():
#     for user_id, sid in active_connections.items():
#         if sid == request.sid:
#             del active_connections[user_id]
#             break
    


# if __name__ == '__main__':
#     print("Starting Socket.IO server...")
#     socketio.run(app, 
#                 debug=True, 
#                 host='127.0.0.1',
#                 port=5000,
#                 allow_unsafe_werkzeug=True)  # Add this for development



j =  [1,2,3,4,4,5]

for n in j :
    print(n + 1)