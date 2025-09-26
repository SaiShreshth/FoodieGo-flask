-- SQL script to add test users to Supabase
-- Note: This script inserts into auth.users and profile tables.

-- Insert 5 test customers into auth.users
INSERT INTO auth.users (id, email, encrypted_password, email_confirmed_at, created_at, updated_at) VALUES
('550e8400-e29b-41d4-a716-446655440000', 'testcustomer1@example.com', '$2b$10$92IXUNpkjO0rOQ5byMi.Ye4oKoEa3Ro9llC/.og/at2.uheWG/igi', '2023-01-01T00:00:00Z', '2023-01-01T00:00:00Z', '2023-01-01T00:00:00Z'),
('550e8400-e29b-41d4-a716-446655440001', 'testcustomer2@example.com', '$2b$10$92IXUNpkjO0rOQ5byMi.Ye4oKoEa3Ro9llC/.og/at2.uheWG/igi', '2023-01-01T00:00:00Z', '2023-01-01T00:00:00Z', '2023-01-01T00:00:00Z'),
('550e8400-e29b-41d4-a716-446655440002', 'testcustomer3@example.com', '$2b$10$92IXUNpkjO0rOQ5byMi.Ye4oKoEa3Ro9llC/.og/at2.uheWG/igi', '2023-01-01T00:00:00Z', '2023-01-01T00:00:00Z', '2023-01-01T00:00:00Z'),
('550e8400-e29b-41d4-a716-446655440003', 'testcustomer4@example.com', '$2b$10$92IXUNpkjO0rOQ5byMi.Ye4oKoEa3Ro9llC/.og/at2.uheWG/igi', '2023-01-01T00:00:00Z', '2023-01-01T00:00:00Z', '2023-01-01T00:00:00Z'),
('550e8400-e29b-41d4-a716-446655440004', 'testcustomer5@example.com', '$2b$10$92IXUNpkjO0rOQ5byMi.Ye4oKoEa3Ro9llC/.og/at2.uheWG/igi', '2023-01-01T00:00:00Z', '2023-01-01T00:00:00Z', '2023-01-01T00:00:00Z');

-- Insert 5 test restaurants into auth.users
INSERT INTO auth.users (id, email, encrypted_password, email_confirmed_at, created_at, updated_at) VALUES
('550e8400-e29b-41d4-a716-446655440005', 'testrestaurant1@example.com', '$2b$10$92IXUNpkjO0rOQ5byMi.Ye4oKoEa3Ro9llC/.og/at2.uheWG/igi', '2023-01-01T00:00:00Z', '2023-01-01T00:00:00Z', '2023-01-01T00:00:00Z'),
('550e8400-e29b-41d4-a716-446655440006', 'testrestaurant2@example.com', '$2b$10$92IXUNpkjO0rOQ5byMi.Ye4oKoEa3Ro9llC/.og/at2.uheWG/igi', '2023-01-01T00:00:00Z', '2023-01-01T00:00:00Z', '2023-01-01T00:00:00Z'),
('550e8400-e29b-41d4-a716-446655440007', 'testrestaurant3@example.com', '$2b$10$92IXUNpkjO0rOQ5byMi.Ye4oKoEa3Ro9llC/.og/at2.uheWG/igi', '2023-01-01T00:00:00Z', '2023-01-01T00:00:00Z', '2023-01-01T00:00:00Z'),
('550e8400-e29b-41d4-a716-446655440008', 'testrestaurant4@example.com', '$2b$10$92IXUNpkjO0rOQ5byMi.Ye4oKoEa3Ro9llC/.og/at2.uheWG/igi', '2023-01-01T00:00:00Z', '2023-01-01T00:00:00Z', '2023-01-01T00:00:00Z'),
('550e8400-e29b-41d4-a716-446655440009', 'testrestaurant5@example.com', '$2b$10$92IXUNpkjO0rOQ5byMi.Ye4oKoEa3Ro9llC/.og/at2.uheWG/igi', '2023-01-01T00:00:00Z', '2023-01-01T00:00:00Z', '2023-01-01T00:00:00Z');

-- Insert 5 test drivers into auth.users
INSERT INTO auth.users (id, email, encrypted_password, email_confirmed_at, created_at, updated_at) VALUES
('550e8400-e29b-41d4-a716-446655440010', 'testdriver1@example.com', '$2b$10$92IXUNpkjO0rOQ5byMi.Ye4oKoEa3Ro9llC/.og/at2.uheWG/igi', '2023-01-01T00:00:00Z', '2023-01-01T00:00:00Z', '2023-01-01T00:00:00Z'),
('550e8400-e29b-41d4-a716-446655440011', 'testdriver2@example.com', '$2b$10$92IXUNpkjO0rOQ5byMi.Ye4oKoEa3Ro9llC/.og/at2.uheWG/igi', '2023-01-01T00:00:00Z', '2023-01-01T00:00:00Z', '2023-01-01T00:00:00Z'),
('550e8400-e29b-41d4-a716-446655440012', 'testdriver3@example.com', '$2b$10$92IXUNpkjO0rOQ5byMi.Ye4oKoEa3Ro9llC/.og/at2.uheWG/igi', '2023-01-01T00:00:00Z', '2023-01-01T00:00:00Z', '2023-01-01T00:00:00Z'),
('550e8400-e29b-41d4-a716-446655440013', 'testdriver4@example.com', '$2b$10$92IXUNpkjO0rOQ5byMi.Ye4oKoEa3Ro9llC/.og/at2.uheWG/igi', '2023-01-01T00:00:00Z', '2023-01-01T00:00:00Z', '2023-01-01T00:00:00Z'),
('550e8400-e29b-41d4-a716-446655440014', 'testdriver5@example.com', '$2b$10$92IXUNpkjO0rOQ5byMi.Ye4oKoEa3Ro9llC/.og/at2.uheWG/igi', '2023-01-01T00:00:00Z', '2023-01-01T00:00:00Z', '2023-01-01T00:00:00Z');

-- Insert 5 test customers into customer_profiles
INSERT INTO customer_profiles (user_id, username, phone_no, address, created_at) VALUES
('550e8400-e29b-41d4-a716-446655440000', 'Test Customer 1', '1234567890', '123 Test St', '2023-01-01T00:00:00Z'),
('550e8400-e29b-41d4-a716-446655440001', 'Test Customer 2', '1234567891', '456 Test Ave', '2023-01-01T00:00:00Z'),
('550e8400-e29b-41d4-a716-446655440002', 'Test Customer 3', '1234567892', '789 Test Blvd', '2023-01-01T00:00:00Z'),
('550e8400-e29b-41d4-a716-446655440003', 'Test Customer 4', '1234567893', '101 Test Ln', '2023-01-01T00:00:00Z'),
('550e8400-e29b-41d4-a716-446655440004', 'Test Customer 5', '1234567894', '202 Test Rd', '2023-01-01T00:00:00Z');

-- Insert 5 test restaurants into restaurant_profiles
INSERT INTO restaurant_profiles (user_id, username, phone_no, restaurant_name, address, created_at) VALUES
('550e8400-e29b-41d4-a716-446655440005', 'Test Restaurant 1', '1234567895', 'Test Eatery 1', '303 Test St', '2023-01-01T00:00:00Z'),
('550e8400-e29b-41d4-a716-446655440006', 'Test Restaurant 2', '1234567896', 'Test Eatery 2', '404 Test Ave', '2023-01-01T00:00:00Z'),
('550e8400-e29b-41d4-a716-446655440007', 'Test Restaurant 3', '1234567897', 'Test Eatery 3', '505 Test Blvd', '2023-01-01T00:00:00Z'),
('550e8400-e29b-41d4-a716-446655440008', 'Test Restaurant 4', '1234567898', 'Test Eatery 4', '606 Test Ln', '2023-01-01T00:00:00Z'),
('550e8400-e29b-41d4-a716-446655440009', 'Test Restaurant 5', '1234567899', 'Test Eatery 5', '707 Test Rd', '2023-01-01T00:00:00Z');

-- Insert 5 test drivers into driver_profiles
INSERT INTO driver_profiles (user_id, username, phone_no, vehicle_number, created_at) VALUES
('550e8400-e29b-41d4-a716-446655440010', 'Test Driver 1', '1234567800', 'ABC123', '2023-01-01T00:00:00Z'),
('550e8400-e29b-41d4-a716-446655440011', 'Test Driver 2', '1234567801', 'DEF456', '2023-01-01T00:00:00Z'),
('550e8400-e29b-41d4-a716-446655440012', 'Test Driver 3', '1234567802', 'GHI789', '2023-01-01T00:00:00Z'),
('550e8400-e29b-41d4-a716-446655440013', 'Test Driver 4', '1234567803', 'JKL012', '2023-01-01T00:00:00Z'),
('550e8400-e29b-41d4-a716-446655440014', 'Test Driver 5', '1234567804', 'MNO345', '2023-01-01T00:00:00Z');
