-- Fix get_all_routes_function to use LEFT JOIN so routes without a driver still appear
-- Previously used INNER JOIN on users which excluded routes where driver_id IS NULL (unassigned)
-- Also fix get_driver_routes_function to be consistent

-- Drop first because return type changes (INTEGER -> BIGINT for total_stops count)
DROP FUNCTION IF EXISTS get_all_routes_function();
DROP FUNCTION IF EXISTS get_driver_routes_function(INTEGER);

CREATE OR REPLACE FUNCTION get_all_routes_function()
RETURNS TABLE (
    id INTEGER,
    full_name VARCHAR,
    total_stops BIGINT,
    date DATE,
    status VARCHAR
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        r.id,
        COALESCE(u.full_name, 'Unassigned')::VARCHAR AS full_name,
        COUNT(s.id) AS total_stops,
        r.date,
        r.status::VARCHAR
    FROM routes r
    LEFT JOIN users u ON r.driver_id = u.id
    LEFT JOIN stops s ON s.route_id = r.id AND s.record_status = 'A'
    WHERE r.record_status = 'A'
    GROUP BY r.id, u.full_name, r.date, r.status
    ORDER BY r.id DESC;
END;
$$ LANGUAGE plpgsql;


CREATE OR REPLACE FUNCTION get_driver_routes_function(p_driver_id INTEGER)
RETURNS TABLE (
    id INTEGER,
    full_name VARCHAR,
    total_stops BIGINT,
    date DATE,
    status VARCHAR
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        r.id,
        COALESCE(u.full_name, 'Unassigned')::VARCHAR AS full_name,
        COUNT(s.id) AS total_stops,
        r.date,
        r.status::VARCHAR
    FROM routes r
    LEFT JOIN users u ON r.driver_id = u.id
    LEFT JOIN stops s ON s.route_id = r.id AND s.record_status = 'A'
    WHERE r.record_status = 'A' AND r.driver_id = p_driver_id
    GROUP BY r.id, u.full_name, r.date, r.status
    ORDER BY r.id DESC;
END;
$$ LANGUAGE plpgsql;
