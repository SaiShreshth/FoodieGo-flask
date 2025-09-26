-- Add acquired_restaurants column to orders table for tracking restaurant acquisitions in multi-restaurant orders
ALTER TABLE orders ADD COLUMN acquired_restaurants TEXT[] DEFAULT '{}';
