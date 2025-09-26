-- Migration to add dish_id column to reviews table for per-item reviews
-- Note: order_id column already exists

-- Add dish_id column to reviews table
ALTER TABLE public.reviews ADD COLUMN dish_id UUID REFERENCES public.dishes(id);

-- Create indexes for performance
CREATE INDEX idx_reviews_dish_id ON public.reviews(dish_id);
-- Note: idx_reviews_order_id index should already exist

-- Update RLS policies to allow customers to review their own orders
-- Customers can insert reviews for orders they placed
CREATE POLICY "Customers can insert reviews for their orders" ON public.reviews
FOR INSERT WITH CHECK (
    user_id = auth.uid() AND
    EXISTS (
        SELECT 1 FROM public.orders
        WHERE id = order_id AND user_id = auth.uid()
    )
);

-- Customers can view reviews they created
CREATE POLICY "Customers can view their reviews" ON public.reviews
FOR SELECT USING (user_id = auth.uid());

-- Restaurants can view reviews for their dishes/restaurants
CREATE POLICY "Restaurants can view reviews for their content" ON public.reviews
FOR SELECT USING (
    user_id_res = auth.uid() OR
    EXISTS (
        SELECT 1 FROM public.dishes
        WHERE id = dish_id AND user_id_res = auth.uid()
    )
);
