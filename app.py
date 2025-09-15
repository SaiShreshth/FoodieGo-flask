from flask import Flask, request, jsonify
import supabase
from supabase import create_client, Client
import os

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

app = Flask(__name__)

# Initialize Supabase clients
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_SERVICE_KEY = os.getenv("SUPABASE_SERVICE_KEY")
SUPABASE_ANON_KEY = os.getenv("SUPABASE_ANON_KEY")

supabase: Client = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)
print("Service Key Loaded:", bool(SUPABASE_SERVICE_KEY))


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


# json ordering format...
# {
#   "authorization": "Bearer YOUR_ACCESS_TOKEN",
#   "order": {
#     "user_id": "user-id-string",
#     "total_price": 120.5,
#     "order_date": "2025-09-10T14:30:00Z"
#   },
#   "order_items": [
#     {
#       "product_id": "prod-1",
#       "quantity": 2,
#       "price": 50.0
#     },
#     {
#       "product_id": "prod-2",
#       "quantity": 1,
#       "price": 20.5
#     }
#   ],
#   "other_info": {
#     "notes": "Please deliver before evening"
#   }
# }

@app.route("/create_order", methods=["POST"])
def create_order():
    try:
        data = request.get_json()

        auth_header = data.get("authorization")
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

        order = data.get("order")
        order_items = data.get("order_items")
        other_info = data.get("other_info", {})

        if not order or not order_items:
            return jsonify({"error": "Order or order items missing"}), 400

        order_data = {
            "user_id": user_id,
            **order,
            **other_info
        }

        order_result = supabase.table("orders").insert(order_data).execute()
        if order_result.get("error"):
            return jsonify({"error": order_result["error"]["message"]}), 500

        order_record = order_result.get("data")[0]
        order_id = order_record["id"]

        for item in order_items:
            item_data = {
                "order_id": order_id,
                **item
            }
            item_result = supabase.table("orderitems").insert(item_data).execute()
            if item_result.get("error"):
                return jsonify({"error": item_result["error"]["message"]}), 500

            backup_item_data = {
                **item,
                "order_id": order_id
            }
            supabase.table("orderitems_backup").insert(backup_item_data).execute()

        backup_order_data = {
            **order,
            **other_info,
            "id": order_id,
            "user_id": user_id
        }
        supabase.table("orders_backup").insert(backup_order_data).execute()

        return jsonify({"message": "Order and items inserted successfully", "order_id": order_id}), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/updateDish', methods=['POST'])
def update_availability():
    data = request.get_json()
    mode = data.get('mode')
    dish_id = data.get('dish_id')
    if mode = 'updateAvailability':
        availability = data.get('availability')
        if availability is not None:
            supabase.table('dishes').update({'availability': availability}).eq('id', dish_id).execute()
            return jsonify({'message': 'Availability updated successfully'}), 200
        else:
            return jsonify({'error': 'Availability not provided'}), 400
    elif mode == 'updateDish':
        return jsonify({'warning':'wait for feature update'}, 200)
    


if __name__ == "__main__":
    app.run(debug=True)
