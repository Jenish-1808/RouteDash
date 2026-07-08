-- Phase 6 Updates for RouteDash

-- 1. Modify users table for driver availability
ALTER TABLE users ADD COLUMN IF NOT EXISTS availability_status VARCHAR(20) DEFAULT 'unavailable';

-- Set default for existing drivers based on is_available boolean (if it existed, though research suggested it was added dynamically or is missing)
-- We will just set them to available if their role is driver.
UPDATE users SET availability_status = 'available' WHERE role = 'driver' AND availability_status = 'unavailable';

-- Function to update driver availability status
CREATE OR REPLACE FUNCTION update_driver_availability_status(p_driver_id INTEGER, p_status VARCHAR)
RETURNS VOID AS $$
BEGIN
    UPDATE users 
    SET availability_status = p_status, 
        updated_at = NOW()
    WHERE id = p_driver_id AND role = 'driver';
END;
$$ LANGUAGE plpgsql;


-- 2. Modify routes table for Smart Driver Assignment
ALTER TABLE routes ALTER COLUMN driver_id DROP NOT NULL;

-- 3. Modify stops table for Failed Delivery Management
ALTER TABLE stops ADD COLUMN IF NOT EXISTS retry_status VARCHAR(20) DEFAULT 'pending';
ALTER TABLE stops ADD COLUMN IF NOT EXISTS failed_at TIMESTAMP NULL;


-- 4. Function for Smart Driver Recommendations
CREATE OR REPLACE FUNCTION get_driver_recommendations(p_route_id INTEGER)
RETURNS TABLE (
    driver_id INTEGER,
    full_name VARCHAR,
    availability_status VARCHAR,
    distance_km DECIMAL,
    pending_stops INTEGER,
    score DECIMAL
) AS $$
DECLARE
    v_first_stop_lat DECIMAL;
    v_first_stop_lng DECIMAL;
BEGIN
    -- Get the coordinates of the first pending stop of the route
    SELECT lat, lng INTO v_first_stop_lat, v_first_stop_lng
    FROM stops
    WHERE route_id = p_route_id AND status = 'pending' AND record_status = 'A'
    ORDER BY COALESCE(optimization_order, 999999), priority
    LIMIT 1;

    RETURN QUERY
    SELECT 
        u.id as driver_id,
        u.full_name,
        u.availability_status,
        -- Haversine distance in km (approximate)
        CASE 
            WHEN v_first_stop_lat IS NOT NULL AND u.current_lat IS NOT NULL THEN
                (6371 * acos(
                    cos(radians(v_first_stop_lat)) * cos(radians(u.current_lat)) *
                    cos(radians(u.current_lng) - radians(v_first_stop_lng)) +
                    sin(radians(v_first_stop_lat)) * sin(radians(u.current_lat))
                ))::DECIMAL(10,2)
            ELSE 
                NULL::DECIMAL(10,2)
        END as distance_km,
        -- Calculate pending stops across all active routes for this driver
        (
            SELECT COALESCE(COUNT(s.id), 0)::INTEGER
            FROM stops s
            JOIN routes r ON s.route_id = r.id
            WHERE r.driver_id = u.id AND r.status IN ('planned', 'in_progress') AND r.record_status = 'A' 
              AND s.status = 'pending' AND s.record_status = 'A'
        ) as pending_stops,
        -- Calculate score: High is better
        -- Max availability = 1000
        -- Distance penalty = distance_km * 10
        -- Workload penalty = pending_stops * 20
        (
            1000.0 - 
            COALESCE(
                (6371 * acos(
                    cos(radians(v_first_stop_lat)) * cos(radians(u.current_lat)) *
                    cos(radians(u.current_lng) - radians(v_first_stop_lng)) +
                    sin(radians(v_first_stop_lat)) * sin(radians(u.current_lat))
                )) * 10.0, 
                500.0 -- Default penalty if no location
            ) - 
            (
                (
                    SELECT COALESCE(COUNT(s.id), 0)
                    FROM stops s
                    JOIN routes r ON s.route_id = r.id
                    WHERE r.driver_id = u.id AND r.status IN ('planned', 'in_progress') AND r.record_status = 'A' 
                    AND s.status = 'pending' AND s.record_status = 'A'
                ) * 20.0
            )
        )::DECIMAL as score
    FROM users u
    WHERE u.role = 'driver' AND u.is_active = TRUE AND u.availability_status = 'available'
    ORDER BY score DESC
    LIMIT 3;
END;
$$ LANGUAGE plpgsql;

-- 5. Function to create a retry route from failed stops
CREATE OR REPLACE FUNCTION create_retry_route_from_failed(
    p_failed_stop_ids INTEGER[], 
    p_created_by INTEGER
) RETURNS INTEGER AS $$
DECLARE
    v_new_route_id INTEGER;
    v_stop_id INTEGER;
    v_date DATE := CURRENT_DATE;
BEGIN
    -- Create new route
    -- We assume 'name' column exists or it's generated. Wait, the `routes` table usually has driver_id, date, status.
    -- Let's check `create_route_function(driver_id, date, created_by)` inside backend.
    -- The routes table might not have a `name` column directly mapped in `create_route_function` in the same way.
    -- Research says `routes` table columns: id, driver_id, date, status, record_status, created_by, updated_by.
    -- I will insert directly mapping those columns.
    INSERT INTO routes (driver_id, date, status, record_status, created_by)
    VALUES (NULL, v_date, 'planned', 'A', p_created_by)
    RETURNING id INTO v_new_route_id;

    -- Copy failed stops to new route
    FOREACH v_stop_id IN ARRAY p_failed_stop_ids
    LOOP
        INSERT INTO stops (
            route_id, address, lat, lng, contact_name, package_id, 
            package_description, priority, status, record_status, retry_status
        )
        SELECT 
            v_new_route_id, address, lat, lng, contact_name, package_id, 
            package_description, priority, 'pending', 'A', 'pending'
        FROM stops WHERE id = v_stop_id;

        -- Mark original stop as retried
        UPDATE stops SET retry_status = 'retried' WHERE id = v_stop_id;
    END LOOP;

    RETURN v_new_route_id;
END;
$$ LANGUAGE plpgsql;

-- 6. Function to fetch failed deliveries
CREATE OR REPLACE FUNCTION get_failed_deliveries()
RETURNS TABLE (
    id INTEGER,
    route_id INTEGER,
    address VARCHAR,
    contact_name VARCHAR,
    package_id VARCHAR,
    priority INTEGER,
    failed_at TIMESTAMP,
    retry_status VARCHAR,
    driver_name VARCHAR
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        s.id, s.route_id, s.address, s.contact_name, s.package_id, s.priority, s.failed_at, s.retry_status,
        u.full_name as driver_name
    FROM stops s
    JOIN routes r ON s.route_id = r.id
    LEFT JOIN users u ON r.driver_id = u.id
    WHERE s.status = 'failed' AND s.record_status = 'A'
    ORDER BY s.failed_at DESC;
END;
$$ LANGUAGE plpgsql;
