-- Add status column to order_items table
ALTER TABLE order_items ADD COLUMN status TEXT DEFAULT 'placed';

-- Optional: Add check constraint for valid statuses
ALTER TABLE order_items ADD CONSTRAINT check_item_status CHECK (status IN ('placed', 'preparing', 'ready_for_pickup', 'picked_up', 'delivered'));
