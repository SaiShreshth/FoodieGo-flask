-- Add columns to order_restaurants table for per-restaurant status tracking
ALTER TABLE order_restaurants ADD COLUMN IF NOT EXISTS approval_status TEXT DEFAULT 'pending';
ALTER TABLE order_restaurants ADD COLUMN IF NOT EXISTS ready_for_pickup BOOLEAN DEFAULT FALSE;
ALTER TABLE order_restaurants ADD COLUMN IF NOT EXISTS delivery_called BOOLEAN DEFAULT FALSE;
ALTER TABLE order_restaurants ADD COLUMN IF NOT EXISTS picked_up BOOLEAN DEFAULT FALSE;

-- Optional: Add check constraints (skip if they already exist)
-- ALTER TABLE order_restaurants ADD CONSTRAINT check_approval_status CHECK (approval_status IN ('pending', 'approved'));
-- ALTER TABLE order_restaurants ADD CONSTRAINT check_delivery_called CHECK (delivery_called IN (TRUE, FALSE));
-- ALTER TABLE order_restaurants ADD CONSTRAINT check_picked_up CHECK (picked_up IN (TRUE, FALSE));
