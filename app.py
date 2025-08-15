import eventlet
eventlet.monkey_patch()

from flask import Flask, jsonify, request
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timedelta
from flask_swagger_ui import get_swaggerui_blueprint
from swagger import create_swagger_blueprint
from time import sleep
import threading
from flask_cors import CORS
import random
import jwt # type: ignore
from flask_socketio import SocketIO
from engineio.payload import Payload

app = Flask(__name__)
CORS(app)
app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql://postgres:123123@localhost/Food Delievery'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# Initialize SocketIO after Flask app
socketio = SocketIO(app, 
                   cors_allowed_origins=["http://localhost:8080"],
                   async_mode='eventlet',
                   ping_timeout=60)

active_connections = {}
app.config['SECRET_KEY'] = 'qwsdcvbnjytrdcvbnjuytrfdcvbnjuytrd'

SWAGGER_URL = '/docs'  
API_URL = '/static/swagger.json' 

swaggerui_blueprint = get_swaggerui_blueprint(
    SWAGGER_URL,
    API_URL,
    config={'app_name': "Food Delivery API"}
)

swagger_blueprint = create_swagger_blueprint()

app.register_blueprint(swaggerui_blueprint, url_prefix=SWAGGER_URL)
app.register_blueprint(swagger_blueprint)


# User model 
class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    email = db.Column(db.String(100))
    password = db.Column(db.String(200))
    role = db.Column(db.String(50))
    phone = db.Column(db.String(15))

# Restaurant model
class Restaurant(db.Model):
    __tablename__ = 'restaurant'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    address = db.Column(db.Text)
    phone = db.Column(db.String(15))

# MenuItem model
class MenuItem(db.Model):
    __tablename__ = 'menu_items'
    id = db.Column(db.Integer, primary_key=True)
    restaurant_id = db.Column(db.Integer, db.ForeignKey('restaurant.id'))
    name = db.Column(db.String(100))
    price = db.Column(db.String(255)) 
    description = db.Column(db.Text)

# Order model
class Order(db.Model): 
    __tablename__ = 'orders' 
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    restaurant_id = db.Column(db.Integer, db.ForeignKey('restaurant.id'))
    status = db.Column(db.String(255), default="pending") 
    total_amount = db.Column(db.String(255))
    order_date = db.Column(db.DateTime, default=datetime.utcnow)

# OrderDetail model
class OrderDetail(db.Model):
    __tablename__ = 'order_details' 
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('orders.id'))  
    menu_item_id = db.Column(db.Integer, db.ForeignKey('menu_items.id'))
    quantity = db.Column(db.Integer)
    price = db.Column(db.String(255))


# Initialize database with sample data
def init_db():
    with app.app_context():
        db.create_all()
        
        # Check if data already exists
        if User.query.first() is None:
            # Create sample users
            users = [
                User(name='John Doe', email='john@example.com', password='password123', role='customer', phone='1234567890'),
                User(name='Jane Smith', email='jane@example.com', password='password123', role='customer', phone='0987654321'),
                User(name='Restaurant Owner', email='owner@restaurant.com', password='password123', role='restaurant', phone='5555555555')
            ]
            for user in users:
                db.session.add(user)
            
            # Create sample restaurants
            restaurants = [
                Restaurant(name='Pizza Palace', address='123 Main St, City', phone='1111111111'),
                Restaurant(name='Burger House', address='456 Oak Ave, City', phone='2222222222'),
                Restaurant(name='Sushi Bar', address='789 Pine Rd, City', phone='3333333333')
            ]
            for restaurant in restaurants:
                db.session.add(restaurant)
            
            db.session.commit()
            
            # Create sample menu items
            menu_items = [
                MenuItem(restaurant_id=1, name='Margherita Pizza', price='12.99', description='Classic tomato and mozzarella'),
                MenuItem(restaurant_id=1, name='Pepperoni Pizza', price='14.99', description='Spicy pepperoni with cheese'),
                MenuItem(restaurant_id=2, name='Classic Burger', price='8.99', description='Beef burger with lettuce and tomato'),
                MenuItem(restaurant_id=2, name='Chicken Burger', price='7.99', description='Grilled chicken burger'),
                MenuItem(restaurant_id=3, name='California Roll', price='9.99', description='Crab, avocado, and cucumber'),
                MenuItem(restaurant_id=3, name='Salmon Nigiri', price='6.99', description='Fresh salmon over rice')
            ]
            for item in menu_items:
                db.session.add(item)
            
            db.session.commit()
            print("Sample data initialized successfully!")



@app.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    
    # Validate input
    if not data or not data.get('email') or not data.get('password'):
        return jsonify({"error": "Email and password are required"}), 400
    
    # Find user by email
    user = User.query.filter_by(email=data.get('email')).first()
    
    if not user or user.password != data.get('password'):
        return jsonify({"error": "Invalid credentials"}), 401
    
    token = jwt.encode({
        'user_id': user.id,
        'exp': datetime.utcnow() + timedelta(hours=24)
    }, app.config['SECRET_KEY'], algorithm='HS256')
    
    # Return user info and token
    return jsonify({
        'message': 'Login successful',
        'user': {
            'id': user.id,
            'name': user.name,
            'email': user.email,
            'role': user.role
        },
        'token': token
    }), 200

@app.route('/orders', methods=['POST'])
def create_order():
    try:
        data = request.get_json()
        
        user_id = data.get('user_id')
        restaurant_id = data.get('restaurant_id')
        menu_items = data.get('menu_items')  

        # Calculate total amount
        total_amount = 0
        order_details = []
        for item in menu_items:
            menu_item_id = item['menu_item_id']
            quantity = item['quantity']
            menu_item = MenuItem.query.get(menu_item_id)
            if menu_item:
                price = float(menu_item.price)
                total_amount += price * quantity
                order_details.append(OrderDetail(menu_item_id=menu_item_id, quantity=quantity, price=price))
            else:
                return jsonify({"error": f"Menu item {menu_item_id} not found"}), 404

        # Create the order
        order = Order(  
            user_id=user_id,
            restaurant_id=restaurant_id,
            total_amount=total_amount
        )
        db.session.add(order)
        db.session.commit()

        # Add order details
        for order_detail in order_details:
            order_detail.order_id = order.id 
            db.session.add(order_detail)

        db.session.commit()

        # Get restaurant details for the notification
        restaurant = Restaurant.query.get(restaurant_id)
        user = User.query.get(user_id)

        # Prepare order items for notification
        items_info = []
        for detail in order_details:
            menu_item = MenuItem.query.get(detail.menu_item_id)
            if menu_item:
                items_info.append({
                    "name": menu_item.name,
                    "quantity": detail.quantity,
                    "price": str(detail.price)
                })

        # Emit new order notification via Socket.IO
        socketio.emit('message', {
            'type': 'new_order',
            'data': {
                'order_id': order.id,
                'restaurant_name': restaurant.name if restaurant else 'Unknown Restaurant',
                'customer_name': user.name if user else 'Unknown Customer',
                'total_amount': str(total_amount),
                'items': items_info,
                'timestamp': datetime.now().isoformat(),
                'message': f'New order #{order.id} received'
            }
        })

        return jsonify({
            "message": "Order created successfully",
            "order_id": order.id 
        }), 201
    except Exception as e:
        print(f"Error creating order: {str(e)}")
        import traceback
        print(traceback.format_exc())
        return jsonify({"error": str(e)}), 500
@app.route('/orders/<int:id>', methods=['GET'])
def get_order(id):
    try:
        print(f"Getting order details for ID: {id}")  # Debug log
        
        # Get the order
        order = Order.query.get(id)
        print(f"Found order: {order}")  # Debug log
        
        if not order:
            print(f"Order {id} not found")  # Debug log
            return jsonify({"error": "Order not found"}), 404

        # Get order details with menu items
        order_details = OrderDetail.query.filter_by(order_id=id).all()
        print(f"Found order details: {order_details}")  # Debug log
        
        items = []
        for detail in order_details:
            menu_item = MenuItem.query.get(detail.menu_item_id)
            if menu_item:
                items.append({
                    "menu_item": menu_item.name,
                    "quantity": detail.quantity,
                    "price": str(detail.price),
                    "menu_item_id": menu_item.id
                })

        # Combine data
        order_data = {
            "id": order.id,
            "user_id": order.user_id,
            "restaurant_id": order.restaurant_id,
            "status": order.status,
            "total_amount": str(order.total_amount),
            "order_date": order.order_date.isoformat(),  # Convert datetime to string
            "items": items
        }
        
        print(f"Returning order data: {order_data}")  # Debug log
        return jsonify(order_data)
        
    except Exception as e:
        print(f"Error getting order: {str(e)}")  # Debug log
        import traceback
        print(traceback.format_exc())  # Print full error traceback
        return jsonify({"error": str(e)}), 500


@app.route('/orders', methods=['GET'])
def get_orders():
    try:
        orders = Order.query.all()
        return jsonify([{
            'id': order.id,
            'user_id': order.user_id,
            'restaurant_id': order.restaurant_id,
            'status': order.status,
            'total_amount': order.total_amount,
            'order_date': order.order_date
        } for order in orders])
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/orders/<int:id>/status', methods=['PUT'])
def update_order_status(id):
    try:
        print(f"Updating status for order ID: {id}")  # Debug log
        
        # Get the new status from request
        data = request.get_json()
        new_status = data.get('status')
        
        if not new_status:
            return jsonify({"error": "New status is required"}), 400
        
        # Get and update the order
        order = Order.query.get(id)
        
        if not order:
            print(f"Order {id} not found")  # Debug log
            return jsonify({"error": "Order not found"}), 404
            
        order.status = new_status
        db.session.commit()
        
        # Get order details for the response
        order_details = OrderDetail.query.filter_by(order_id=id).all()
        items = []
        for detail in order_details:
            menu_item = MenuItem.query.get(detail.menu_item_id)
            if menu_item:
                items.append({
                    "menu_item": menu_item.name,
                    "quantity": detail.quantity,
                    "price": str(detail.price),
                    "menu_item_id": menu_item.id
                })

        # Prepare order data
        order_data = {
            "id": order.id,
            "user_id": order.user_id,
            "restaurant_id": order.restaurant_id,
            "status": order.status,
            "total_amount": str(order.total_amount),
            "order_date": order.order_date.isoformat(),
            "items": items
        }

        # Emit websocket event with the update
        socketio.emit('message', {
            'type': 'order_update',
            'data': {
                'order_id': id,
                'status': new_status,
                'timestamp': datetime.now().isoformat(),
                'message': f'Order is {new_status}'
            }
        })
        
        print(f"Order {id} status updated to {new_status}")  # Debug log
        return jsonify(order_data)
        
    except Exception as e:
        print(f"Error updating order status: {str(e)}")  # Debug log
        import traceback
        print(traceback.format_exc())  # Print full error traceback
        return jsonify({"error": str(e)}), 500

def get_status_message(order_id, status):
    """Generate appropriate status message based on status"""
    messages = {
        'pending': f"Order #{order_id} has been placed and is pending confirmation",
        'confirmed': f"Order #{order_id} has been confirmed by the restaurant",
        'preparing': f"The restaurant is preparing your order #{order_id}",
        'on_way': f"Your order #{order_id} is on the way!",
        'delivered': f"Order #{order_id} has been delivered. Enjoy your meal!"
    }
    return messages.get(status, f"Order #{order_id} status: {status}")
@app.route('/restaurants', methods=['GET'])
def get_restaurants():
    try:
        restaurants = Restaurant.query.all()
        return jsonify([{
            'id': restaurant.id,
            'name': restaurant.name,
            'address': restaurant.address,
            'phone': restaurant.phone,
            'coverImage': '/placeholder-restaurant.jpg'  
        } for restaurant in restaurants])
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/restaurants/<int:restaurant_id>', methods=['GET'])
def get_restaurant(restaurant_id):
    try:
        restaurant = Restaurant.query.get(restaurant_id)
        if not restaurant:
            return jsonify({"error": "Restaurant not found"}), 404
            
        return jsonify({
            'id': restaurant.id,
            'name': restaurant.name,
            'address': restaurant.address,
            'phone': restaurant.phone
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/restaurants/<int:restaurant_id>/menu', methods=['GET'])
def get_restaurant_menu(restaurant_id):
    try:
        menu_items = MenuItem.query.filter_by(restaurant_id=restaurant_id).all()
        return jsonify([{
            'id': item.id,
            'name': item.name,
            'price': item.price,
            'description': item.description
        } for item in menu_items])
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/users', methods=['GET'])
def get_users():
    try:
        users = User.query.all()
        return jsonify([{
            'id': user.id,
            'name': user.name,
            'email': user.email,
            'role': user.role,
            'phone': user.phone
        } for user in users])
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/init-db', methods=['POST'])
def initialize_database():
    try:
        init_db()
        return jsonify({"message": "Database initialized successfully!"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    
# WebSocket event handlers
@socketio.on('connect')
def handle_connect():
    try:
        token = request.args.get('token')
        if token:
            decoded = jwt.decode(token, app.config['SECRET_KEY'], algorithms=['HS256'])
            user_id = decoded['user_id']
            active_connections[user_id] = request.sid
            socketio.emit('connection_established', {
                'status': 'connected',
                'user_id': user_id
            }, room=request.sid)
    except Exception as e:
        socketio.emit('error', {'message': str(e)}, room=request.sid)

@socketio.on('disconnect')
def handle_disconnect():
    for user_id, sid in active_connections.items():
        if sid == request.sid:
            del active_connections[user_id]
            break
    


if __name__ == '__main__':
    print("Initializing database...")
    init_db()
    print("Starting Socket.IO server...")
    socketio.run(app, 
                debug=True, 
                host='127.0.0.1',
                port=5000,
                allow_unsafe_werkzeug=True)
    