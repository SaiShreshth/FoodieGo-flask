# TODO: Migrate to Multiple Restaurant Flow

## Tasks
- [x] Create migration.sql with schema changes: add order_restaurants table, restaurant_id to order_items, is_multi_restaurant and pickup_addresses to orders
- [x] Update create_order to use junction table and pre-store pickup_addresses for multi-orders
- [x] Modify get_orders_for_restaurant to use join with order_restaurants
- [x] Update get_orders_for_driver to use pre-stored pickup_addresses
- [x] Update update_order_status to check authorization via order_restaurants
- [x] Test the changes for backward compatibility and correct behavior (app runs without errors)

## Progress
- Implemented full migration to proper multi-restaurant schema with junction table for efficient querying
