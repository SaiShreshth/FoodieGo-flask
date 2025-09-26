-- Migration script to support multiple restaurants in orders

-- Step 1: Add new columns to orders table
ALTER TABLE public.orders ADD COLUMN is_multi_restaurant BOOLEAN DEFAULT FALSE;
ALTER TABLE public.orders ADD COLUMN pickup_addresses JSONB;

-- Step 2: Change restaurant_ids to JSONB for better querying
ALTER TABLE public.orders ALTER COLUMN restaurant_ids TYPE JSONB USING restaurant_ids::jsonb;

-- Step 3: Add restaurant_id to order_items
ALTER TABLE public.order_items ADD COLUMN restaurant_id UUID REFERENCES auth.users(id);

-- Step 4: Create order_restaurants junction table
CREATE TABLE public.order_restaurants (
    id UUID NOT NULL DEFAULT gen_random_uuid(),
    order_id UUID NOT NULL REFERENCES public.orders(id) ON DELETE CASCADE,
    restaurant_id UUID NOT NULL REFERENCES auth.users(id),
    PRIMARY KEY (order_id, restaurant_id),
    UNIQUE (id)
);

-- Step 5: Create indexes for performance
CREATE INDEX idx_order_restaurants_order_id ON public.order_restaurants(order_id);
CREATE INDEX idx_order_restaurants_restaurant_id ON public.order_restaurants(restaurant_id);
CREATE INDEX idx_order_items_restaurant_id ON public.order_items(restaurant_id);
CREATE INDEX idx_orders_is_multi_restaurant ON public.orders(is_multi_restaurant);

-- Step 6: Migrate existing data
-- For multi-restaurant orders, insert multiple rows
INSERT INTO public.order_restaurants (order_id, restaurant_id)
SELECT o.id, jsonb_array_elements_text(o.restaurant_ids)::uuid
FROM public.orders o
WHERE o.restaurant_ids IS NOT NULL;

-- For single restaurant orders without restaurant_ids
INSERT INTO public.order_restaurants (order_id, restaurant_id)
SELECT o.id, o.user_id_res
FROM public.orders o
WHERE o.restaurant_ids IS NULL AND o.user_id_res IS NOT NULL;

-- Set is_multi_restaurant flag
UPDATE public.orders
SET is_multi_restaurant = CASE
    WHEN jsonb_array_length(restaurant_ids) > 1 THEN TRUE
    ELSE FALSE
END
WHERE restaurant_ids IS NOT NULL;

-- Populate pickup_addresses for existing multi-restaurant orders
UPDATE public.orders
SET pickup_addresses = (
    SELECT jsonb_agg(
        jsonb_build_object(
            'restaurant_id', rp.user_id,
            'restaurant_name', rp.restaurant_name,
            'address', rp.address
        )
    )
    FROM jsonb_array_elements_text(restaurant_ids) AS rid
    JOIN public.restaurant_profiles rp ON rp.user_id = rid::uuid
)
WHERE restaurant_ids IS NOT NULL AND jsonb_array_length(restaurant_ids) > 1;

-- For order_items, set restaurant_id if not set (for single restaurant orders)
UPDATE public.order_items
SET restaurant_id = o.user_id_res
FROM public.orders o
WHERE order_items.order_id = o.id AND order_items.restaurant_id IS NULL;

-- Step 7: Update RLS policies (assuming Supabase RLS is enabled)
-- Note: Adjust these based on your actual RLS setup
-- For order_restaurants, allow restaurants to see their orders
CREATE POLICY "Restaurants can view their order associations" ON public.order_restaurants
FOR SELECT USING (
    restaurant_id = auth.uid()
);

-- For orders, restaurants can see orders where they are associated
CREATE POLICY "Restaurants can view their orders" ON public.orders
FOR SELECT USING (
    EXISTS (
        SELECT 1 FROM public.order_restaurants
        WHERE order_id = orders.id AND restaurant_id = auth.uid()
    )
);

-- For order_items, restaurants can see items from their restaurant
CREATE POLICY "Restaurants can view their order items" ON public.order_items
FOR SELECT USING (
    restaurant_id = auth.uid()
);

-- Drivers can view orders assigned to them
CREATE POLICY "Drivers can view their orders" ON public.orders
FOR SELECT USING (
    user_id_dri = auth.uid()
);

-- Customers can view their orders
CREATE POLICY "Customers can view their orders" ON public.orders
FOR SELECT USING (
    user_id = auth.uid()
);

-- Step 8: Optional - Deprecate old columns after migration
-- ALTER TABLE public.orders DROP COLUMN user_id_res; -- Keep for backward compatibility if needed
-- ALTER TABLE public.orders DROP COLUMN restaurant_ids; -- Keep for backward compatibility if needed
