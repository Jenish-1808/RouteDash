-- Function to find planned routes that can accept new stops (merge candidates)
-- Filters: same warehouse, same date, planned status, under stop limit, active record
CREATE OR REPLACE FUNCTION get_merge_candidate_routes(
    p_warehouse_id INTEGER,
    p_date DATE,
    p_max_stops INTEGER DEFAULT 10
)
RETURNS TABLE (
    route_id INTEGER,
    driver_id INTEGER,
    driver_name VARCHAR,
    warehouse_id INTEGER,
    stop_count BIGINT,
    route_date DATE,
    driver_lat DECIMAL,
    driver_lng DECIMAL,
    availability_status VARCHAR
) AS $$
BEGIN
    RETURN QUERY
    SELECT
        r.id AS route_id,
        r.driver_id,
        COALESCE(u.full_name, 'Unassigned')::VARCHAR AS driver_name,
        r.warehouse_id,
        COUNT(s.id) AS stop_count,
        r.date AS route_date,
        u.current_lat AS driver_lat,
        u.current_lng AS driver_lng,
        u.availability_status
    FROM routes r
    LEFT JOIN users u ON r.driver_id = u.id
    LEFT JOIN stops s ON s.route_id = r.id AND s.record_status = 'A'
    WHERE r.status = 'planned'
      AND r.record_status = 'A'
      AND r.date = p_date
      AND (r.warehouse_id = p_warehouse_id OR (r.warehouse_id IS NULL AND p_warehouse_id IS NULL))
    GROUP BY r.id, r.driver_id, u.full_name, r.warehouse_id, r.date, u.current_lat, u.current_lng, u.availability_status
    HAVING COUNT(s.id) < p_max_stops
    ORDER BY COUNT(s.id) ASC;
END;
$$ LANGUAGE plpgsql;
