from flask import Blueprint, jsonify

def create_swagger_blueprint():
    swagger_bp = Blueprint('swagger', __name__)

    @swagger_bp.route('/static/swagger.json')
    def swagger_spec():
        return jsonify({
            "swagger": "2.0",
            "info": {
                "title": "Food Delivery API",
                "version": "1.0.0",
                "description": "API for managing food delivery system."
            },
            "host": "127.0.0.1:5000",
            "basePath": "/",
            "schemes": ["http"],
            "paths": {
                "/orders": {
                    "post": {
                        "summary": "Create an order",
                        "description": "Creates an order with multiple menu items.",
                        "parameters": [
                            {
                                "name": "order",
                                "in": "body",
                                "required": True,
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "user_id": {
                                            "type": "integer",
                                            "description": "ID of the user placing the order",
                                            "example": 1
                                        },
                                        "restaurant_id": {
                                            "type": "integer",
                                            "description": "ID of the restaurant",
                                            "example": 2
                                        },
                                        "menu_items": {
                                            "type": "array",
                                            "description": "List of menu items in the order",
                                            "items": {
                                                "type": "object",
                                                "properties": {
                                                    "menu_item_id": {
                                                        "type": "integer",
                                                        "description": "ID of the menu item",
                                                        "example": 1
                                                    },
                                                    "quantity": {
                                                        "type": "integer",
                                                        "description": "Quantity of the menu item",
                                                        "example": 2
                                                    }
                                                },
                                                "required": ["menu_item_id", "quantity"]
                                            }
                                        }
                                    }
                                }
                            }
                        ],
                        "responses": {
                            "201": {
                                "description": "Order created successfully",
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "message": {
                                            "type": "string",
                                            "example": "Order created successfully"
                                        },
                                        "order_id": {
                                            "type": "integer",
                                            "example": 1
                                        }
                                    }
                                }
                            },
                            "404": {
                                "description": "Menu item not found"
                            },
                            "400": {
                                "description": "Invalid request data"
                            }
                        }
                    }
                },
                "/orders/{id}": {
                    "get": {
                        "summary": "Get order details by ID",
                        "parameters": [
                            {
                                "name": "id",
                                "in": "path",
                                "required": True,
                                "type": "integer",
                                "description": "ID of the order"
                            }
                        ],
                        "responses": {
                            "200": {
                                "description": "Order details retrieved successfully",
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "id": {"type": "integer"},
                                        "user_id": {"type": "integer"},
                                        "restaurant_id": {"type": "integer"},
                                        "status": {"type": "string"},
                                        "total_amount": {"type": "string"},
                                        "order_date": {"type": "string"},
                                        "items": {
                                            "type": "array",
                                            "items": {
                                                "type": "object",
                                                "properties": {
                                                    "menu_item": {"type": "string"},
                                                    "quantity": {"type": "integer"},
                                                    "price": {"type": "string"}
                                                }
                                            }
                                        }
                                    }
                                }
                            },
                            "404": {
                                "description": "Order not found"
                            }
                        }
                    }
                },
                "/orders/{id}/status": {
                    "put": {
                        "summary": "Update order status",
                        "parameters": [
                            {
                                "name": "id",
                                "in": "path",
                                "required": True,
                                "type": "integer",
                                "description": "ID of the order"
                            },
                            {
                                "name": "status",
                                "in": "body",
                                "required": True,
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "status": {
                                            "type": "string",
                                            "enum": ["pending", "confirmed", "delivered"]
                                        }
                                    }
                                }
                            }
                        ],
                        "responses": {
                            "200": {
                                "description": "Order status updated",
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "message": {
                                            "type": "string",
                                            "example": "Order status updated to confirmed"
                                        },
                                        "order_id": {
                                            "type": "integer",
                                            "example": 1
                                        },
                                        "status": {
                                            "type": "string",
                                            "example": "confirmed"
                                        }
                                    }
                                }
                            },
                            "400": {
                                "description": "Invalid status"
                            },
                            "404": {
                                "description": "Order not found"
                            }
                        }
                    }
                }
            }
        })
    
    return swagger_bp
