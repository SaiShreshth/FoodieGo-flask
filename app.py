from flask import Flask, request, jsonify
import supabase
from supabase import create_client, Client
import os
import requests
import json

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

app = Flask(__name__)

# Initialize Supabase clients
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_SERVICE_KEY = os.getenv("SUPABASE_SERVICE_KEY")
SUPABASE_ANON_KEY = os.getenv("SUPABASE_ANON_KEY")

# Global API base URL for easy configuration
API_BASE_URL = f"{SUPABASE_URL}/rest/v1"

supabase: Client = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)
print("Service Key Loaded:", bool(SUPABASE_SERVICE_KEY))


def get_authenticated_user_and_client():
    """Validate Authorization header and return (user_id, authed_client).

    - Expects header: Authorization: Bearer <access_token>
    - Verifies token using anon client
    - Returns a per-request Supabase client with the user's token applied so RLS policies are enforced
    """
    auth_header = request.headers.get("Authorization")
    access_token = None
    if auth_header and auth_header.startswith("Bearer "):
        access_token = auth_header.split(" ")[1]
    else:
        # Fallbacks: try JSON body or query string for clients that can't set headers
        try:
            data = request.get_json(silent=True) or {}
        except Exception:
            data = {}
        token_candidate = (
            data.get("authorization")
            or data.get("access_token")
            or request.args.get("authorization")
            or request.args.get("access_token")
        )
        if token_candidate and isinstance(token_candidate, str):
            if token_candidate.startswith("Bearer "):
                access_token = token_candidate.split(" ")[1]
            else:
                access_token = token_candidate
    if not access_token:
        return None, None, (jsonify({"error": "Missing or invalid token"}), 401)

    # Verify user using anon key
    supabase_auth = create_client(SUPABASE_URL, SUPABASE_ANON_KEY)
    user_response = supabase_auth.auth.get_user(access_token)

    if not hasattr(user_response, 'user') or not user_response.user:
        return None, None, (jsonify({"error": "Invalid token"}), 401)

    user = user_response.user
    user_id = user.id

    # Create a per-request client that acts on behalf of the user (RLS enforced)
    user_client: Client = create_client(SUPABASE_URL, SUPABASE_ANON_KEY)
    # Attach the user's JWT so PostgREST uses it
    try:
        # Newer supabase-py exposes postgrest.auth(token); keep both for compatibility
        if hasattr(user_client, 'postgrest') and hasattr(user_client.postgrest, 'auth'):
            user_client.postgrest.auth(access_token)
        elif hasattr(user_client, 'auth') and hasattr(user_client.auth, 'set_auth'):  # fallback API
            user_client.auth.set_auth(access_token)
    except Exception:
        # If setting auth fails, treat as unauthorized
        return None, None, (jsonify({"error": "Failed to authorize client"}), 401)

    return user_id, user_client, None


@app.route("/create_user", methods=["POST"])
def create_user():
    try:
        data = request.get_json()
        email = data.get("email")
        password = data.get("password")
        username = data.get("username")
        user_type = data.get("user_type")
        phone_no = data.get("phone_no")
        address = data.get("address")
        restaurant_name = data.get("restaurant_name")
        vehicle_number = data.get("vehicle_number")

        if not email or not password or not username or not user_type:
            return jsonify({"error": "Missing required fields"}), 400

        # Create admin client using service key
        supabase_admin = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)
        result = supabase_admin.auth.admin.create_user(email, password)

        if hasattr(result, 'error') and result.error:
            return jsonify({"error": result.error.message}), 400

        if not hasattr(result, 'user') or not result.user:
            return jsonify({"error": "Failed to create user"}), 500

        user_id = result.user.id

        # Insert into profile table based on user type
        if user_type == "customer":
            supabase_admin.table('customer_profiles').insert({
                'user_id': user_id,
                'username': username,
                'phone_no': phone_no,
                'address': address,
                'created_at': '2023-01-01T00:00:00Z'
            }).execute()
        elif user_type == "restaurant":
            supabase_admin.table('restaurant_profiles').insert({
                'user_id': user_id,
                'username': username,
                'phone_no': phone_no,
                'restaurant_name': restaurant_name,
                'address': address,
                'created_at': '2023-01-01T00:00:00Z'
            }).execute()
        elif user_type == "driver":
            supabase_admin.table('driver_profiles').insert({
                'user_id': user_id,
                'username': username,
                'phone_no': phone_no,
                'vehicle_number': vehicle_number,
                'created_at': '2023-01-01T00:00:00Z'
            }).execute()

        return jsonify({"message": "User created successfully", "user_id": user_id}), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/delete_user", methods=["POST"])
def delete_user():
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        return jsonify({"error": "Missing or invalid token"}), 401

    access_token = auth_header.split(" ")[1]

    # Verify user using anon key
    supabase_auth = create_client(SUPABASE_URL, SUPABASE_ANON_KEY)
    user_response = supabase_auth.auth.get_user(access_token)

    if not hasattr(user_response, 'user') or not user_response.user:
        return jsonify({"error": "Invalid token"}), 401

    user = user_response.user
    user_id = user.id

    try:
        # Create admin client using service key
        supabase_admin = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)
        result = supabase_admin.auth.admin.delete_user(user_id)

        if hasattr(result, 'error') and result.error:
            return jsonify({"error": result.error.message}), 400

        return jsonify({"message": "User deleted successfully"}), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# Expected request JSON:
# {
#   "order": {
#     "delivery_address": "123 Main St",
#     "status": "placed",
#     "user_id_res": "<restaurant_user_uuid>", // kept for backward compatibility
#     "user_id_dri": "<driver_user_uuid>", // kept for backward compatibility
#     "restaurant_ids": ["<restaurant_user_uuid1>", "<restaurant_user_uuid2>"] // NEW: multiple restaurants
#   },
#   "order_items": [
#     { "dish_id": "<dish_uuid>", "quantity": 2, "price": 50.0, "restaurant_id": "<restaurant_user_uuid>" },
#     { "dish_id": "<dish_uuid>", "quantity": 1, "price": 20.5, "restaurant_id": "<restaurant_user_uuid>" }
#   ]
# }

@app.route("/create_order", methods=["POST"])
def create_order():
    try:
        data = request.get_json()
        user_id, user_client, auth_error = get_authenticated_user_and_client()
        if auth_error:
            return auth_error

        order_data = data.get("order")
        order_items_data = data.get("order_items")

        if not order_data or not order_items_data:
            return jsonify({"error": "Missing order data or order items"}), 400

        # 1. Create the main order record payload
        order_payload = {
            "user_id": user_id,
            "delivery_address": order_data.get("delivery_address"),
            "status": order_data.get("status", "placed"),
        }

        # Handle multiple restaurants
        restaurant_ids = order_data.get("restaurant_ids")
        if restaurant_ids and isinstance(restaurant_ids, list) and len(restaurant_ids) > 0:
            order_payload["is_multi_restaurant"] = len(restaurant_ids) > 1
            order_payload["restaurant_ids"] = restaurant_ids  # JSONB array
            order_payload["user_id_res"] = restaurant_ids[0]  # Keep for backward compatibility
        else:
            # Backward compatibility: single restaurant
            if order_data.get("user_id_res"):
                order_payload["user_id_res"] = order_data.get("user_id_res")
                order_payload["restaurant_ids"] = [order_data.get("user_id_res")]
                order_payload["is_multi_restaurant"] = False

        # Only include optional driver field if provided
        if order_data.get("user_id_dri"):
            order_payload["user_id_dri"] = order_data.get("user_id_dri")

        print("Inserting order:", json.dumps(order_payload))
        order_response = user_client.table("orders").insert(order_payload).execute()
        print("Order response:", order_response)

        if getattr(order_response, 'error', None) or not order_response.data:
            error_message = getattr(order_response, 'error', 'No data returned')
            if hasattr(error_message, 'message'):
                error_message = error_message.message
            return jsonify({"error": f"Failed to create order: {error_message}"}), 500

        order_id = order_response.data[0]["id"]

        # Insert into order_restaurants junction table
        restaurants_to_insert = [{"order_id": order_id, "restaurant_id": rid, "approval_status": "pending", "ready_for_pickup": False, "delivery_called": False, "picked_up": False} for rid in restaurant_ids or [order_data.get("user_id_res")]]
        if restaurants_to_insert:
            restaurants_response = user_client.table("order_restaurants").insert(restaurants_to_insert).execute()
            if getattr(restaurants_response, 'error', None):
                user_client.table("orders").delete().eq("id", order_id).execute()
                error_message = getattr(restaurants_response, 'error', 'Failed to insert restaurants')
                if hasattr(error_message, 'message'):
                    error_message = error_message.message
                return jsonify({"error": f"Failed to associate restaurants: {error_message}"}), 500

        # For multi-restaurant orders, pre-store pickup addresses
        if restaurant_ids and len(restaurant_ids) > 1:
            pickup_addresses = []
            for rid in restaurant_ids:
                try:
                    profile_response = user_client.table("restaurant_profiles").select("restaurant_name, address").eq("user_id", rid).execute()
                    if profile_response.data and len(profile_response.data) > 0:
                        profile = profile_response.data[0]
                        pickup_addresses.append({
                            "restaurant_id": rid,
                            "restaurant_name": profile.get("restaurant_name", "Unknown Restaurant"),
                            "address": profile.get("address") or "Address not provided"
                        })
                except Exception as e:
                    print(f"Error fetching address for restaurant {rid}: {e}")
            if pickup_addresses:
                update_response = user_client.table("orders").update({"pickup_addresses": pickup_addresses}).eq("id", order_id).execute()
                if getattr(update_response, 'error', None):
                    print(f"Warning: Failed to update pickup_addresses: {getattr(update_response, 'error', 'Unknown error')}")

        # 2. Prepare order items
        items_to_insert = []
        for item in order_items_data:
            if not all(k in item for k in ["dish_id", "quantity", "price"]):
                user_client.table("orders").delete().eq("id", order_id).execute()
                return jsonify({"error": "Invalid data in one or more order items"}), 400

            item_payload = {
                "order_id": order_id,
                "dish_id": item["dish_id"],
                "quantity": item["quantity"],
                "price": item["price"],
                "status": "placed",  # Set initial status
            }

            # Add restaurant_id if provided (for multi-restaurant orders), else use user_id_res
            if item.get("restaurant_id"):
                item_payload["restaurant_id"] = item["restaurant_id"]
            else:
                item_payload["restaurant_id"] = order_payload.get("user_id_res")

            items_to_insert.append(item_payload)

        if not items_to_insert:
            user_client.table("orders").delete().eq("id", order_id).execute()
            return jsonify({"error": "No valid order items provided"}), 400

        # 3. Insert all order items in a single batch
        print("Inserting items:", items_to_insert)
        items_response = user_client.table("order_items").insert(items_to_insert).execute()
        print("Items response:", items_response)
        
        if getattr(items_response, 'error', None):
            user_client.table("orders").delete().eq("id", order_id).execute()
            error_message = getattr(items_response, 'error', 'Failed to insert items')
            if hasattr(error_message, 'message'):
                error_message = error_message.message
            return jsonify({"error": f"Failed to insert order items: {error_message}"}), 500

        return jsonify({
            "message": "Order created successfully",
            "order_id": order_id
        }), 200

    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        return jsonify({"error": "An unexpected server error occurred."}), 500

# @app.route('/updateDish', methods=['POST'])
# def update_dish():
#     data = request.get_json()
#     print('Recieved data: ', data)

    
    # auth_header = request.headers.get("Authorization")
    # if not auth_header or not auth_header.startswith("Bearer "):
    #     return jsonify({"error": "Missing or invalid token"}), 401

    # access_token = auth_header.split(" ")[1]

    # # Verify user using anon key
    # supabase_auth = create_client(SUPABASE_URL, SUPABASE_ANON_KEY)
    # user_response = supabase_auth.auth.get_user(access_token)

    # if not hasattr(user_response, 'user') or not user_response.user:
    #     return jsonify({"error": "Invalid token"}), 401

    # user = user_response.user
    # user_id = user.id

    # mode = data.get('mode')
    # dish_id = data.get('dish_id')
    # print("Mode: ", mode)
    # print("Dish_id: ", dish_id)
    # if not dish_id:
    #     return jsonify({'error': 'Dish ID is missing'}), 400
    # if mode == 'updateAvailability':
    #     if data.get('availability') is None:
    #         return jsonify({'error': 'Availability is missing'}), 400
    #     availability = data.get('availability')
    #     print("availability: ",availability)
    #     if availability is not None:
    #         finalvalue = 'true' if availability else 'false'
    #         result = supabase.table('dishes').update({'availability': finalvalue}).eq('id', dish_id).execute()
    #         print(result)
    #         return jsonify({'message': 'Availability updated successfully'}), 200
    #     else:
    #         return jsonify({'error': 'Availability not provided'}), 400
    # elif mode == 'updateDish':
    #     return jsonify({'warning':'wait for feature update'}, 200)
@app.route('/updateDish', methods=['POST'])
def update_availability():
    try:
        data = request.get_json()
        print('Received data: ', data)

        mode = data.get('mode')
        dish_id = data.get('dish_id')
        
        if not dish_id:
            return jsonify({'error': 'Dish ID is missing'}), 400

        if mode == 'updateAvailability':
            availability = data.get('availability')
            
            if availability is None:
                return jsonify({'error': 'Availability is missing'}), 400
            
            print("availability: ", availability)
            
            try:
                # Solution 1: Direct HTTP request to PostgREST API
                url = f"{API_BASE_URL}/dishes"
                headers = {
                    'apikey': SUPABASE_SERVICE_KEY,
                    'Authorization': f'Bearer {SUPABASE_SERVICE_KEY}',
                    'Content-Type': 'application/json',
                    'Prefer': 'return=representation'
                }
                
                # Use URL parameter instead of body filter
                params = {'id': f'eq.{dish_id}'}
                update_data = {'availability': availability}
                
                response = requests.patch(url, 
                                        headers=headers, 
                                        params=params, 
                                        json=update_data)
                
                print("HTTP Response status:", response.status_code)
                print("HTTP Response:", response.text)
                
                if response.status_code == 200:
                    return jsonify({'message': 'Availability updated successfully'}), 200
                elif response.status_code == 406:
                    return jsonify({'error': 'No rows updated. Check if dish_id exists'}), 404
                else:
                    return jsonify({'error': f'Update failed: {response.text}'}), response.status_code
                    
            except Exception as e:
                print(f"HTTP request error: {str(e)}")
                return jsonify({'error': f'Update failed: {str(e)}'}), 500
                
        elif mode == 'updateDish':
            return jsonify({'warning': 'Wait for feature update'}), 200
        else:
            return jsonify({'error': 'Invalid mode'}), 400
            
    except Exception as e:
        print(f"General error: {str(e)}")
        return jsonify({'error': f'Server error: {str(e)}'}), 500



@app.route("/get_orders_for_restaurant", methods=["GET"])
def get_orders_for_restaurant():
    try:
        user_id, user_client, auth_error = get_authenticated_user_and_client()
        if auth_error:
            return auth_error

        # Fetch orders for this restaurant using junction table
        orders_response = user_client.table("orders").select("*, order_restaurants!inner(*)").eq("order_restaurants.restaurant_id", user_id).execute()
        if getattr(orders_response, 'error', None):
            error_message = getattr(orders_response, 'error', 'Failed to fetch orders')
            if hasattr(error_message, 'message'):
                error_message = error_message.message
            return jsonify({"error": f"Failed to fetch orders: {error_message}"}), 500

        orders = orders_response.data
        if not orders:
            return jsonify({"orders": []}), 200

        # Fetch order items for each order, only for this restaurant
        orders_with_items = []
        for order in orders:
            order_id = order["id"]
            items_response = user_client.table("order_items").select("*, dishes(name, price)").eq("order_id", order_id).eq("restaurant_id", user_id).execute()
            if getattr(items_response, 'error', None):
                order["items"] = []
            else:
                order["items"] = items_response.data

            # Add restaurant-specific status from order_restaurants
            if order.get("order_restaurants"):
                restaurant_data = next((r for r in order.get("order_restaurants", []) if r.get("restaurant_id") == user_id), None)
                if restaurant_data:
                    order["restaurant_status"] = {
                        "approval_status": restaurant_data.get("approval_status"),
                        "ready_for_pickup": restaurant_data.get("ready_for_pickup"),
                        "delivery_called": restaurant_data.get("delivery_called"),
                        "picked_up": restaurant_data.get("picked_up")
                    }

            orders_with_items.append(order)

        return jsonify({"orders": orders_with_items}), 200

    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        return jsonify({"error": "An unexpected server error occurred."}), 500

@app.route("/get_orders_for_driver", methods=["GET"])
def get_orders_for_driver():
    try:
        user_id, user_client, auth_error = get_authenticated_user_and_client()
        if auth_error:
            return auth_error

        # Fetch orders assigned to the authenticated driver
        orders_response = user_client.table("orders").select("*").eq("user_id_dri", user_id).execute()
        if getattr(orders_response, 'error', None):
            error_message = getattr(orders_response, 'error', 'Failed to fetch orders')
            if hasattr(error_message, 'message'):
                error_message = error_message.message
            return jsonify({"error": f"Failed to fetch orders: {error_message}"}), 500

        orders = orders_response.data
        if not orders:
            return jsonify({"orders": []}), 200

        # Fetch order items for each order
        orders_with_items = []
        for order in orders:
            order_id = order["id"]
            items_response = user_client.table("order_items").select("*, dishes(name, price)").eq("order_id", order_id).execute()
            if getattr(items_response, 'error', None):
                order["items"] = []
            else:
                order["items"] = items_response.data

            # Fetch restaurant statuses from order_restaurants
            restaurants_response = user_client.table("order_restaurants").select("*").eq("order_id", order_id).execute()
            if getattr(restaurants_response, 'error', None):
                order["restaurant_statuses"] = []
            else:
                order["restaurant_statuses"] = restaurants_response.data

            # Pickup addresses are pre-stored in the order
            if not order.get("pickup_addresses"):
                # Fallback: build from restaurant_ids if not set
                pickup_addresses = []
                if order.get("restaurant_ids"):
                    for rest_id in order.get("restaurant_ids", []):
                        try:
                            profile_response = user_client.table("restaurant_profiles").select("restaurant_name, address").eq("user_id", rest_id).execute()
                            if profile_response.data and len(profile_response.data) > 0:
                                profile = profile_response.data[0]
                                pickup_addresses.append({
                                    "restaurant_id": rest_id,
                                    "restaurant_name": profile.get("restaurant_name", "Unknown Restaurant"),
                                    "address": profile.get("address", "Address not available")
                                })
                        except Exception as e:
                            print(f"Error fetching address for restaurant {rest_id}: {e}")
                order["pickup_addresses"] = pickup_addresses

            orders_with_items.append(order)

        return jsonify({"orders": orders_with_items}), 200

    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        return jsonify({"error": "An unexpected server error occurred."}), 500

@app.route("/get_available_orders_for_driver", methods=["GET"])
def get_available_orders_for_driver():
    try:
        user_id, user_client, auth_error = get_authenticated_user_and_client()
        if auth_error:
            return auth_error

        # Fetch available orders (confirmed status, no driver assigned)
        orders_response = user_client.table("orders").select("*").eq("status", "confirmed").is_("user_id_dri", "null").execute()
        if getattr(orders_response, 'error', None):
            error_message = getattr(orders_response, 'error', 'Failed to fetch available orders')
            if hasattr(error_message, 'message'):
                error_message = error_message.message
            return jsonify({"error": f"Failed to fetch available orders: {error_message}"}), 500

        orders = orders_response.data
        if not orders:
            return jsonify({"orders": []}), 200

        # Fetch order items for each order
        orders_with_items = []
        for order in orders:
            order_id = order["id"]
            items_response = user_client.table("order_items").select("*, dishes(name, price)").eq("order_id", order_id).execute()
            if getattr(items_response, 'error', None):
                order["items"] = []
            else:
                order["items"] = items_response.data

            # Fetch restaurant statuses from order_restaurants
            restaurants_response = user_client.table("order_restaurants").select("*").eq("order_id", order_id).execute()
            if getattr(restaurants_response, 'error', None):
                order["restaurant_statuses"] = []
            else:
                order["restaurant_statuses"] = restaurants_response.data

            # Pickup addresses are pre-stored in the order
            if not order.get("pickup_addresses"):
                # Fallback: build from restaurant_ids if not set
                pickup_addresses = []
                if order.get("restaurant_ids"):
                    for rest_id in order.get("restaurant_ids", []):
                        try:
                            profile_response = user_client.table("restaurant_profiles").select("restaurant_name, address").eq("user_id", rest_id).execute()
                            if profile_response.data and len(profile_response.data) > 0:
                                profile = profile_response.data[0]
                                pickup_addresses.append({
                                    "restaurant_id": rest_id,
                                    "restaurant_name": profile.get("restaurant_name", "Unknown Restaurant"),
                                    "address": profile.get("address", "Address not available")
                                })
                        except Exception as e:
                            print(f"Error fetching address for restaurant {rest_id}: {e}")
                order["pickup_addresses"] = pickup_addresses

            orders_with_items.append(order)

        return jsonify({"orders": orders_with_items}), 200

    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        return jsonify({"error": "An unexpected server error occurred."}), 500

@app.route("/update_order_status", methods=["POST"])
def update_order_status():
    try:
        data = request.get_json()
        user_id, user_client, auth_error = get_authenticated_user_and_client()
        if auth_error:
            return auth_error

        order_id = data.get("order_id")
        new_status = data.get("status")

        if not order_id or not new_status:
            return jsonify({"error": "Missing order_id or status"}), 400

        # Check if restaurant is associated with the order
        check_response = user_client.table("order_restaurants").select("id").eq("order_id", order_id).eq("restaurant_id", user_id).execute()
        if not check_response.data:
            return jsonify({"error": "Unauthorized"}), 403

        # Update order status
        update_response = user_client.table("orders").update({"status": new_status}).eq("id", order_id).execute()
        if getattr(update_response, 'error', None):
            error_message = getattr(update_response, 'error', 'Failed to update status')
            if hasattr(error_message, 'message'):
                error_message = error_message.message
            return jsonify({"error": f"Failed to update status: {error_message}"}), 500

        return jsonify({"message": "Order status updated successfully"}), 200

    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        return jsonify({"error": "An unexpected server error occurred."}), 500


@app.route("/update_item_status", methods=["POST"])
def update_item_status():
    try:
        data = request.get_json()
        user_id, user_client, auth_error = get_authenticated_user_and_client()
        if auth_error:
            return auth_error

        order_item_id = data.get("order_item_id")
        new_status = data.get("status")

        if not order_item_id or not new_status:
            return jsonify({"error": "Missing order_item_id or status"}), 400

        # Check if the item belongs to the restaurant
        item_response = user_client.table("order_items").select("restaurant_id").eq("id", order_item_id).execute()
        if getattr(item_response, 'error', None) or not item_response.data:
            return jsonify({"error": "Item not found"}), 404

        item = item_response.data[0]
        if item["restaurant_id"] != user_id:
            return jsonify({"error": "Unauthorized"}), 403

        # Validate status transition (e.g., only from 'placed' to 'ready_for_pickup')
        if new_status not in ['ready_for_pickup'] and item.get('status', 'placed') != 'placed':
            return jsonify({"error": "Invalid status transition"}), 400

        # Update item status
        update_response = user_client.table("order_items").update({"status": new_status}).eq("id", order_item_id).execute()
        if getattr(update_response, 'error', None):
            error_message = getattr(update_response, 'error', 'Failed to update item status')
            if hasattr(error_message, 'message'):
                error_message = error_message.message
            return jsonify({"error": f"Failed to update item status: {error_message}"}), 500

        # Check if all items from this restaurant are ready, update order_restaurants if needed
        # First, get order_id and restaurant_id from item
        item_full = user_client.table("order_items").select("order_id, restaurant_id").eq("id", order_item_id).execute()
        if item_full.data:
            order_id = item_full.data[0]['order_id']
            restaurant_id = item_full.data[0]['restaurant_id']
            # Get all items from this restaurant in the order
            restaurant_items = user_client.table("order_items").select("status").eq("order_id", order_id).eq("restaurant_id", restaurant_id).execute()
            all_restaurant_ready = all(item['status'] == 'ready_for_pickup' for item in restaurant_items.data)
            if all_restaurant_ready:
                # Update order_restaurants to set ready_for_pickup = true
                user_client.table("order_restaurants").update({"ready_for_pickup": True}).eq("order_id", order_id).eq("restaurant_id", restaurant_id).execute()

        return jsonify({"message": "Item status updated successfully"}), 200

    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        return jsonify({"error": "An unexpected server error occurred."}), 500




@app.route("/pickup_items", methods=["POST"])
def pickup_items():
    try:
        data = request.get_json()
        user_id, user_client, auth_error = get_authenticated_user_and_client()
        if auth_error:
            return auth_error

        order_id = data.get("order_id")
        restaurant_id = data.get("restaurant_id")

        if not order_id or not restaurant_id:
            return jsonify({"error": "Missing order_id or restaurant_id"}), 400

        # Check if driver is assigned to this order
        order_response = user_client.table("orders").select("restaurant_ids").eq("id", order_id).eq("user_id_dri", user_id).execute()
        if getattr(order_response, 'error', None) or not order_response.data:
            return jsonify({"error": "Order not found or not assigned to this driver"}), 404

        # Get all items for this restaurant in the order
        items_response = user_client.table("order_items").select("id, status").eq("order_id", order_id).eq("restaurant_id", restaurant_id).execute()
        if getattr(items_response, 'error', None) or not items_response.data:
            return jsonify({"error": "No items found for this restaurant"}), 404

        items = items_response.data
        # Check if all items are ready for pickup
        if not all(item["status"] == "ready_for_pickup" for item in items):
            return jsonify({"error": "Cannot pickup: Not all items are ready"}), 400

        # Update all items to picked_up
        item_ids = [item["id"] for item in items]
        update_items_response = user_client.table("order_items").update({"status": "picked_up"}).in_("id", item_ids).execute()
        if getattr(update_items_response, 'error', None):
            error_message = getattr(update_items_response, 'error', 'Failed to update items')
            if hasattr(error_message, 'message'):
                error_message = error_message.message
            return jsonify({"error": f"Failed to pickup items: {error_message}"}), 500

        # Check if all items in the order are picked_up
        all_order_items = user_client.table("order_items").select("status").eq("order_id", order_id).execute()
        if all_order_items.data and all(item["status"] == "picked_up" for item in all_order_items.data):
            # Update order status to waiting for delivery
            user_client.table("orders").update({"status": "waiting for delivery"}).eq("id", order_id).execute()

        return jsonify({"message": "Items picked up successfully"}), 200

    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        return jsonify({"error": "An unexpected server error occurred."}), 500


@app.route("/call_for_delivery_restaurant", methods=["POST"])
def call_for_delivery_restaurant():
    try:
        data = request.get_json()
        user_id, user_client, auth_error = get_authenticated_user_and_client()
        if auth_error:
            return auth_error

        order_id = data.get("order_id")

        if not order_id:
            return jsonify({"error": "Missing order_id"}), 400

        # Check if restaurant is associated with the order
        order_restaurant_response = user_client.table("order_restaurants").select("ready_for_pickup").eq("order_id", order_id).eq("restaurant_id", user_id).execute()
        if getattr(order_restaurant_response, 'error', None) or not order_restaurant_response.data:
            return jsonify({"error": "Restaurant not associated with this order"}), 403

        restaurant_data = order_restaurant_response.data[0]
        if not restaurant_data["ready_for_pickup"]:
            return jsonify({"error": "Restaurant not ready for pickup"}), 400

        # Update delivery_called for this restaurant
        update_response = user_client.table("order_restaurants").update({"delivery_called": True}).eq("order_id", order_id).eq("restaurant_id", user_id).execute()
        if getattr(update_response, 'error', None):
            error_message = getattr(update_response, 'error', 'Failed to call for delivery')
            if hasattr(error_message, 'message'):
                error_message = error_message.message
            return jsonify({"error": f"Failed to call for delivery: {error_message}"}), 500

        # Check if all restaurants have called for delivery
        all_restaurants_response = user_client.table("order_restaurants").select("delivery_called").eq("order_id", order_id).execute()
        if getattr(all_restaurants_response, 'error', None):
            error_message = getattr(all_restaurants_response, 'error', 'Failed to check delivery calls')
            if hasattr(error_message, 'message'):
                error_message = error_message.message
            return jsonify({"error": f"Failed to check delivery calls: {error_message}"}), 500

        all_called = all(item['delivery_called'] for item in all_restaurants_response.data)
        if all_called:
            # Update order status to 'order called for delivery'
            order_update = user_client.table("orders").update({"status": "order called for delivery"}).eq("id", order_id).execute()
            if getattr(order_update, 'error', None):
                error_message = getattr(order_update, 'error', 'Failed to update order status')
                if hasattr(error_message, 'message'):
                    error_message = error_message.message
                return jsonify({"error": f"Failed to update order status: {error_message}"}), 500

        return jsonify({"message": "Delivery called successfully"}), 200

    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        return jsonify({"error": "An unexpected server error occurred."}), 500


@app.route("/accept_order", methods=["POST"])
def accept_order():
    try:
        print("Accept order endpoint called")
        data = request.get_json()
        print(f"Received data: {data}")
        user_id, user_client, auth_error = get_authenticated_user_and_client()
        if auth_error:
            print(f"Auth error: {auth_error}")
            return auth_error

        order_id = data.get("order_id")
        print(f"Order ID: {order_id}, User ID: {user_id}")
        if not order_id:
            return jsonify({"error": "Missing order_id"}), 400

        # Check if driver already has an active order (one order at a time)
        active_orders_response = user_client.table("orders").select("id").eq("user_id_dri", user_id).filter("status", "in", "(waiting for delivery,order called for delivery)").execute()

        if getattr(active_orders_response, 'error', None):
            error_message = getattr(active_orders_response, 'error', 'Failed to check active orders')
            if hasattr(error_message, 'message'):
                error_message = error_message.message
            return jsonify({"error": f"Failed to check active orders: {error_message}"}), 500

        if active_orders_response.data and len(active_orders_response.data) > 0:
            return jsonify({"error": "Driver can only handle one order at a time"}), 409

        # Get access token for HTTP request
        auth_header = request.headers.get("Authorization")
        access_token = None
        if auth_header and auth_header.startswith("Bearer "):
            access_token = auth_header.split(" ")[1]

        # Update order to assign driver and change status using direct HTTP to avoid library issues
        print("Attempting to update order...")
        url = f"{API_BASE_URL}/orders"
        headers = {
            'apikey': SUPABASE_ANON_KEY,
            'Authorization': f'Bearer {access_token}',
            'Content-Type': 'application/json',
            'Prefer': 'return=representation'
        }
        update_data = {
            "user_id_dri": user_id,
            "status": "waiting for delivery"
        }
        params = {
            'id': f'eq.{order_id}',
            'user_id_dri': 'is.null',
            'status': 'in.(confirmed,"order called for delivery")'
        }
        response = requests.patch(url, headers=headers, params=params, json=update_data)

        print(f"HTTP Response status: {response.status_code}")
        print(f"HTTP Response: {response.text}")

        if response.status_code != 200:
            return jsonify({"error": f"Failed to accept order: {response.text}"}), response.status_code

        response_data = response.json()
        if not response_data:
            print("No data returned - order might already be assigned")
            return jsonify({"error": "Order already assigned"}), 409

        print("Order accepted successfully")
        return jsonify({"message": "Order accepted successfully"}), 200

    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        import traceback
        print(traceback.format_exc())
        return jsonify({"error": "An unexpected server error occurred."}), 500

@app.route("/update_order_status_driver", methods=["POST"])
def update_order_status_driver():
    try:
        data = request.get_json()
        user_id, user_client, auth_error = get_authenticated_user_and_client()
        if auth_error:
            return auth_error

        order_id = data.get("order_id")
        new_status = data.get("status")

        if not order_id or not new_status:
            return jsonify({"error": "Missing order_id or status"}), 400

        # For multi-restaurant orders, check if all restaurants are acquired before allowing 'waiting for delivery'
        if new_status == "waiting for delivery":
            order_response = user_client.table("orders").select("restaurant_ids, acquired_restaurants").eq("id", order_id).eq("user_id_dri", user_id).execute()
            if getattr(order_response, 'error', None):
                error_message = getattr(order_response, 'error', 'Failed to fetch order')
                if hasattr(error_message, 'message'):
                    error_message = error_message.message
                return jsonify({"error": f"Failed to fetch order: {error_message}"}), 500

            if order_response.data and len(order_response.data) > 0:
                order = order_response.data[0]
                restaurant_ids = order.get("restaurant_ids", [])
                acquired_restaurants = order.get("acquired_restaurants", [])

                # Check if all restaurants in restaurant_ids are in acquired_restaurants
                if not all(rid in acquired_restaurants for rid in restaurant_ids):
                    return jsonify({"error": "Cannot change status to 'waiting for delivery' until all restaurants are acquired"}), 400

        # Update order status for driver user
        update_response = user_client.table("orders").update({"status": new_status}).eq("id", order_id).eq("user_id_dri", user_id).execute()
        if getattr(update_response, 'error', None):
            error_message = getattr(update_response, 'error', 'Failed to update status')
            if hasattr(error_message, 'message'):
                error_message = error_message.message
            return jsonify({"error": f"Failed to update status: {error_message}"}), 500

        return jsonify({"message": "Order status updated successfully"}), 200

    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        return jsonify({"error": "An unexpected server error occurred."}), 500


@app.route("/acquire_restaurant_for_order", methods=["POST"])
def acquire_restaurant_for_order():
    try:
        data = request.get_json()
        user_id, user_client, auth_error = get_authenticated_user_and_client()
        if auth_error:
            return auth_error

        order_id = data.get("order_id")
        restaurant_id = data.get("restaurant_id")

        if not order_id or not restaurant_id:
            return jsonify({"error": "Missing order_id or restaurant_id"}), 400

        # Check if driver is assigned to this order
        order_response = user_client.table("orders").select("restaurant_ids, acquired_restaurants").eq("id", order_id).eq("user_id_dri", user_id).execute()
        if getattr(order_response, 'error', None):
            error_message = getattr(order_response, 'error', 'Failed to fetch order')
            if hasattr(error_message, 'message'):
                error_message = error_message.message
            return jsonify({"error": f"Failed to fetch order: {error_message}"}), 500

        if not order_response.data or len(order_response.data) == 0:
            return jsonify({"error": "Order not found or not assigned to this driver"}), 404

        order = order_response.data[0]
        restaurant_ids = order.get("restaurant_ids", [])
        acquired_restaurants = order.get("acquired_restaurants", [])

        # Check if restaurant_id is in restaurant_ids
        if restaurant_id not in restaurant_ids:
            return jsonify({"error": "Restaurant not associated with this order"}), 400

        # Check if already acquired
        if restaurant_id in acquired_restaurants:
            return jsonify({"message": "Restaurant already acquired"}), 200

        # Add restaurant_id to acquired_restaurants
        new_acquired = acquired_restaurants + [restaurant_id]

        # Update order
        update_response = user_client.table("orders").update({"acquired_restaurants": new_acquired}).eq("id", order_id).execute()
        if getattr(update_response, 'error', None):
            error_message = getattr(update_response, 'error', 'Failed to update acquired restaurants')
            if hasattr(error_message, 'message'):
                error_message = error_message.message
            return jsonify({"error": f"Failed to acquire restaurant: {error_message}"}), 500

        return jsonify({"message": "Restaurant acquired successfully"}), 200

    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        return jsonify({"error": "An unexpected server error occurred."}), 500


@app.route("/confirm_delivery", methods=["POST"])
def confirm_delivery():
    try:
        data = request.get_json()
        user_id, user_client, auth_error = get_authenticated_user_and_client()
        if auth_error:
            return auth_error

        order_id = data.get("order_id")

        if not order_id:
            return jsonify({"error": "Missing order_id"}), 400

        # Update order status to 'delivered' for customer user, only if status is 'waiting for confirmation'
        update_response = user_client.table("orders").update({"status": "delivered"}).eq("id", order_id).eq("user_id", user_id).eq("status", "waiting for confirmation").execute()
        if getattr(update_response, 'error', None):
            error_message = getattr(update_response, 'error', 'Failed to confirm delivery')
            if hasattr(error_message, 'message'):
                error_message = error_message.message
            return jsonify({"error": f"Failed to confirm delivery: {error_message}"}), 500

        if not update_response.data:
            return jsonify({"error": "Order not found or not in waiting for confirmation status"}), 404

        return jsonify({"message": "Delivery confirmed successfully"}), 200

    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        return jsonify({"error": "An unexpected server error occurred."}), 500

@app.route("/approve_restaurant_order", methods=["POST"])
def approve_restaurant_order():
    try:
        data = request.get_json()
        user_id, user_client, auth_error = get_authenticated_user_and_client()
        if auth_error:
            return auth_error

        order_id = data.get("order_id")

        if not order_id:
            return jsonify({"error": "Missing order_id"}), 400

        # Check if restaurant is associated with the order and update approval_status
        update_response = user_client.table("order_restaurants").update({"approval_status": "approved"}).eq("order_id", order_id).eq("restaurant_id", user_id).execute()
        if getattr(update_response, 'error', None):
            error_message = getattr(update_response, 'error', 'Failed to approve order')
            if hasattr(error_message, 'message'):
                error_message = error_message.message
            return jsonify({"error": f"Failed to approve order: {error_message}"}), 500

        if not update_response.data:
            return jsonify({"error": "Restaurant not associated with this order"}), 403

        # Check if all restaurants have approved
        all_approvals = user_client.table("order_restaurants").select("approval_status").eq("order_id", order_id).execute()
        if getattr(all_approvals, 'error', None):
            error_message = getattr(all_approvals, 'error', 'Failed to check approvals')
            if hasattr(error_message, 'message'):
                error_message = error_message.message
            return jsonify({"error": f"Failed to check approvals: {error_message}"}), 500

        all_approved = all(item['approval_status'] == 'approved' for item in all_approvals.data)
        if all_approved:
            # Update order status to 'confirmed'
            order_update = user_client.table("orders").update({"status": "confirmed"}).eq("id", order_id).execute()
            if getattr(order_update, 'error', None):
                error_message = getattr(order_update, 'error', 'Failed to update order status')
                if hasattr(error_message, 'message'):
                    error_message = error_message.message
                return jsonify({"error": f"Failed to update order status: {error_message}"}), 500

        return jsonify({"message": "Order approved successfully"}), 200

    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        return jsonify({"error": "An unexpected server error occurred."}), 500


@app.route("/get_restaurant_addresses", methods=["POST"])
def get_restaurant_addresses():
    try:
        data = request.get_json()
        user_id, user_client, auth_error = get_authenticated_user_and_client()
        if auth_error:
            return auth_error

        restaurant_ids = data.get("restaurant_ids", [])
        if not restaurant_ids:
            return jsonify({"error": "Missing restaurant_ids"}), 400

        # Get restaurant profiles with addresses
        addresses = []
        for rest_id in restaurant_ids:
            try:
                profile_response = user_client.table("restaurant_profiles").select("restaurant_name, address").eq("user_id", rest_id).execute()
                if profile_response.data and len(profile_response.data) > 0:
                    profile = profile_response.data[0]
                    address = profile.get("address")
                    if address is None or address.strip() == "":
                        address = "Address not provided"
                    addresses.append({
                        "restaurant_id": rest_id,
                        "restaurant_name": profile.get("restaurant_name", "Unknown Restaurant"),
                        "address": address
                    })
            except Exception as e:
                print(f"Error fetching address for restaurant {rest_id}: {e}")
                addresses.append({
                    "restaurant_id": rest_id,
                    "restaurant_name": "Unknown Restaurant",
                    "address": "Address not provided"
                })

        return jsonify({"addresses": addresses}), 200

    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        return jsonify({"error": "An unexpected server error occurred."}), 500

@app.route("/get_top_ordered_dishes", methods=["GET"])
def get_top_ordered_dishes():
    try:
        user_id, user_client, auth_error = get_authenticated_user_and_client()
        if auth_error:
            return auth_error

        # Get top 3 most ordered dishes from order_items
        try:
            # First get all order items with their quantities
            orders_response = user_client.table("orders").select("order_items(*)").filter("status", "in", "(placed,confirmed,waiting for confirmation,waiting for delivery,delivered)").execute()

            if getattr(orders_response, 'error', None):
                error_message = getattr(orders_response, 'error', 'Failed to fetch orders')
                if hasattr(error_message, 'message'):
                    error_message = error_message.message
                return jsonify({"error": f"Failed to fetch orders: {error_message}"}), 500

            # Count dish occurrences
            dish_count = {}
            if orders_response.data:
                for order in orders_response.data:
                    order_items = order.get('order_items', [])
                    if order_items:
                        for item in order_items:
                            dish_id = item.get('dish_id')
                            quantity = item.get('quantity', 1)
                            if dish_id:
                                dish_count[dish_id] = dish_count.get(dish_id, 0) + quantity

            # Get top 3 most ordered dish IDs
            top_dish_ids = sorted(dish_count.items(), key=lambda x: x[1], reverse=True)[:3]
            top_dish_ids = [dish_id for dish_id, count in top_dish_ids]

            # If no top ordered dishes found, get 3 random dishes
            if not top_dish_ids:
                # Get 3 random dishes from available dishes
                random_dishes_response = user_client.table("dishes").select("*").limit(3).execute()
                if getattr(random_dishes_response, 'error', None):
                    return jsonify({"dishes": []}), 200

                dishes = []
                if random_dishes_response.data:
                    for dish in random_dishes_response.data:
                        restaurant_id = dish.get('user_id_res')
                        if restaurant_id:
                            try:
                                profile_response = user_client.table("restaurant_profiles").select("restaurant_name").eq("user_id", restaurant_id).execute()
                                restaurant_name = "Unknown Restaurant"
                                if profile_response.data and len(profile_response.data) > 0:
                                    restaurant_name = profile_response.data[0].get("restaurant_name", "Unknown Restaurant")

                                dishes.append({
                                    "id": dish.get("id"),
                                    "name": dish.get("name"),
                                    "price": dish.get("price"),
                                    "image": dish.get("image"),
                                    "user_id_res": restaurant_id,
                                    "restaurantName": restaurant_name,
                                    "order_count": 0,  # Random dishes have 0 order count
                                    "is_random": True  # Flag to indicate these are random dishes
                                })
                            except Exception as e:
                                print(f"Error fetching restaurant for dish {dish.get('id')}: {e}")
                                dishes.append({
                                    "id": dish.get("id"),
                                    "name": dish.get("name"),
                                    "price": dish.get("price"),
                                    "image": dish.get("image"),
                                    "user_id_res": restaurant_id,
                                    "restaurantName": "Unknown Restaurant",
                                    "order_count": 0,
                                    "is_random": True
                                })
                return jsonify({"dishes": dishes}), 200

            # Fetch dish details for top dishes
            dishes_response = user_client.table("dishes").select("*").inFilter("id", top_dish_ids).execute()

            if getattr(dishes_response, 'error', None):
                error_message = getattr(dishes_response, 'error', 'Failed to fetch dishes')
                if hasattr(error_message, 'message'):
                    error_message = error_message.message
                return jsonify({"error": f"Failed to fetch dishes: {error_message}"}), 500

            # Get restaurant names for the dishes
            dishes = []
            if dishes_response.data:
                for dish in dishes_response.data:
                    restaurant_id = dish.get('user_id_res')
                    if restaurant_id:
                        try:
                            profile_response = user_client.table("restaurant_profiles").select("restaurant_name").eq("user_id", restaurant_id).execute()
                            restaurant_name = "Unknown Restaurant"
                            if profile_response.data and len(profile_response.data) > 0:
                                restaurant_name = profile_response.data[0].get("restaurant_name", "Unknown Restaurant")

                            dishes.append({
                                "id": dish.get("id"),
                                "name": dish.get("name"),
                                "price": dish.get("price"),
                                "image": dish.get("image"),
                                "user_id_res": restaurant_id,
                                "restaurantName": restaurant_name,
                                "order_count": dish_count.get(str(dish.get("id")), 0)
                            })
                        except Exception as e:
                            print(f"Error fetching restaurant for dish {dish.get('id')}: {e}")
                            dishes.append({
                                "id": dish.get("id"),
                                "name": dish.get("name"),
                                "price": dish.get("price"),
                                "image": dish.get("image"),
                                "user_id_res": restaurant_id,
                                "restaurantName": "Unknown Restaurant",
                                "order_count": dish_count.get(str(dish.get("id")), 0)
                            })

            # Sort dishes by order count (most popular first)
            dishes.sort(key=lambda x: x['order_count'], reverse=True)

            return jsonify({"dishes": dishes}), 200

        except Exception as e:
            print(f"Error in get_top_ordered_dishes: {e}")
            return jsonify({"error": "An unexpected server error occurred."}), 500

    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        return jsonify({"error": "An unexpected server error occurred."}), 500


@app.route("/get_restaurant_rating", methods=["GET"])
def get_restaurant_rating():
    try:
        user_id, user_client, auth_error = get_authenticated_user_and_client()
        if auth_error:
            return auth_error

        restaurant_id = request.args.get("restaurant_id")
        if not restaurant_id:
            return jsonify({"error": "Missing restaurant_id"}), 400

        # Get average rating for all reviews of this restaurant's dishes
        reviews_response = user_client.table("reviews").select("rating").eq("restaurant_id", restaurant_id).execute()
        if getattr(reviews_response, 'error', None):
            error_message = getattr(reviews_response, 'error', 'Failed to fetch reviews')
            if hasattr(error_message, 'message'):
                error_message = error_message.message
            return jsonify({"error": f"Failed to fetch reviews: {error_message}"}), 500

        reviews = reviews_response.data
        if not reviews or len(reviews) == 0:
            return jsonify({"average_rating": 0.0, "review_count": 0}), 200

        total_rating = sum(review['rating'] for review in reviews if review['rating'] is not None)
        average_rating = total_rating / len(reviews)

        return jsonify({"average_rating": average_rating, "review_count": len(reviews)}), 200

    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        return jsonify({"error": "An unexpected server error occurred."}), 500


@app.route("/get_dish_rating", methods=["GET"])
def get_dish_rating():
    try:
        user_id, user_client, auth_error = get_authenticated_user_and_client()
        if auth_error:
            return auth_error

        dish_id = request.args.get("dish_id")
        if not dish_id:
            return jsonify({"error": "Missing dish_id"}), 400

        # Get average rating for this dish
        reviews_response = user_client.table("reviews").select("rating").eq("dish_id", dish_id).execute()
        if getattr(reviews_response, 'error', None):
            error_message = getattr(reviews_response, 'error', 'Failed to fetch reviews')
            if hasattr(error_message, 'message'):
                error_message = error_message.message
            return jsonify({"error": f"Failed to fetch reviews: {error_message}"}), 500

        reviews = reviews_response.data
        if not reviews or len(reviews) == 0:
            return jsonify({"average_rating": 0.0, "review_count": 0}), 200

        total_rating = sum(review['rating'] for review in reviews if review['rating'] is not None)
        average_rating = total_rating / len(reviews)

        return jsonify({"average_rating": average_rating, "review_count": len(reviews)}), 200

    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        return jsonify({"error": "An unexpected server error occurred."}), 500


@app.route("/get_top_dishes_with_ratings", methods=["GET"])
def get_top_dishes_with_ratings():
    """Optimized endpoint that returns top ordered dishes with ratings in one call"""
    try:
        user_id, user_client, auth_error = get_authenticated_user_and_client()
        if auth_error:
            return auth_error

        # Use fallback method since Supabase doesn't support complex SQL directly
        return get_top_dishes_with_ratings_fallback(user_client)

    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        return jsonify({"error": "An unexpected server error occurred."}), 500


def get_top_dishes_with_ratings_fallback(user_client):
    """Optimized fallback: fetch top dishes, then all reviews for those dishes in one query"""
    try:
        # Get top 10 most ordered dishes (increased from 3 for better coverage)
        orders_response = user_client.table("orders").select("order_items(*)").filter("status", "in", "(placed,confirmed,waiting for confirmation,waiting for delivery,delivered)").execute()

        if getattr(orders_response, 'error', None):
            return jsonify({"dishes": []}), 200

        # Count dish occurrences
        dish_count = {}
        if orders_response.data:
            for order in orders_response.data:
                order_items = order.get('order_items', [])
                if order_items:
                    for item in order_items:
                        dish_id = item.get('dish_id')
                        quantity = item.get('quantity', 1)
                        if dish_id:
                            dish_count[dish_id] = dish_count.get(dish_id, 0) + quantity

        # Get top dish IDs
        top_dish_items = sorted(dish_count.items(), key=lambda x: x[1], reverse=True)[:10]
        top_dish_ids = [dish_id for dish_id, count in top_dish_items]

        if not top_dish_ids:
            # Get some random dishes as fallback
            random_response = user_client.table("dishes").select("""
                id, name, price, image_url, user_id_res,
                restaurant_profiles!dishes_user_id_res_fkey(restaurant_name)
            """).limit(3).execute()
            if getattr(random_response, 'error', None):
                return jsonify({"dishes": []}), 200

            dishes = []
            if random_response.data:
                for dish in random_response.data:
                    restaurant_name = "Unknown Restaurant"
                    if dish.get("restaurant_profiles") and len(dish["restaurant_profiles"]) > 0:
                        restaurant_name = dish["restaurant_profiles"][0].get("restaurant_name", "Unknown Restaurant")

                    dishes.append({
                        "id": dish["id"],
                        "name": dish["name"],
                        "price": dish["price"],
                        "image": dish["image_url"],
                        "user_id_res": dish["user_id_res"],
                        "restaurantName": restaurant_name,
                        "order_count": 0,
                        "average_rating": 0.0,
                        "review_count": 0
                    })
            return jsonify({"dishes": dishes}), 200

        # Get dish details with restaurant names
        dishes_response = user_client.table("dishes").select("""
            id, name, price, image_url, user_id_res,
            restaurant_profiles!dishes_user_id_res_fkey(restaurant_name)
        """).in_("id", top_dish_ids).execute()

        if getattr(dishes_response, 'error', None):
            return jsonify({"dishes": []}), 200

        # Fetch ALL reviews for these top dish IDs in ONE query (much faster)
        if top_dish_ids:
            reviews_response = user_client.table("reviews").select("dish_id, rating").in_("dish_id", top_dish_ids).execute()
            if getattr(reviews_response, 'error', None):
                print(f"Warning: Could not fetch reviews: {getattr(reviews_response, 'error', 'Unknown error')}")
                reviews_data = []
            else:
                reviews_data = reviews_response.data
        else:
            reviews_data = []

        # Compute ratings in Python (efficient for small number of top dishes)
        dish_ratings = {}
        for review in reviews_data:
            dish_id = str(review.get('dish_id'))
            rating = review.get('rating')
            if rating is not None:
                if dish_id not in dish_ratings:
                    dish_ratings[dish_id] = {'ratings': [], 'count': 0}
                dish_ratings[dish_id]['ratings'].append(rating)
                dish_ratings[dish_id]['count'] += 1

        # Calculate averages
        for dish_id, data in dish_ratings.items():
            if data['ratings']:
                avg_rating = sum(data['ratings']) / len(data['ratings'])
                dish_ratings[dish_id] = {
                    'average_rating': round(avg_rating, 1),
                    'review_count': len(data['ratings'])
                }

        # Build final dishes list
        dishes = []
        for dish in dishes_response.data:
            dish_id = str(dish["id"])
            order_count = dish_count.get(dish_id, 0)

            # Get rating info
            rating_info = dish_ratings.get(dish_id, {'average_rating': 0.0, 'review_count': 0})

            restaurant_name = "Unknown Restaurant"
            if dish.get("restaurant_profiles") and len(dish["restaurant_profiles"]) > 0:
                restaurant_name = dish["restaurant_profiles"][0].get("restaurant_name", "Unknown Restaurant")

            dishes.append({
                "id": dish_id,
                "name": dish["name"],
                "price": dish["price"],
                "image": dish["image_url"],
                "user_id_res": dish["user_id_res"],
                "restaurantName": restaurant_name,
                "order_count": order_count,
                "average_rating": rating_info['average_rating'],
                "review_count": rating_info['review_count']
            })

        # Sort by order count (descending)
        dishes.sort(key=lambda x: x['order_count'], reverse=True)

        return jsonify({"dishes": dishes}), 200

    except Exception as e:
        print(f"Error in optimized fallback: {e}")
        return jsonify({"dishes": []}), 200


if __name__ == "__main__":
    app.run(debug=True)
