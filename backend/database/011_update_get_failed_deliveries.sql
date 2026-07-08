-- Fix: cast TEXT columns to VARCHAR to match function return type,
-- filter to show only pending and retried failed stops (exclude permanently_failed)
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
    driver_name VARCHAR,
    failure_reason VARCHAR,
    retry_count INTEGER,
    review_status VARCHAR
) AS $$
BEGIN
    RETURN QUERY
    SELECT
        s.id, s.route_id, s.address::VARCHAR, s.contact_name::VARCHAR, s.package_id::VARCHAR,
        s.priority, s.failed_at, s.retry_status::VARCHAR,
        u.full_name::VARCHAR as driver_name, s.failure_reason::VARCHAR,
        COALESCE(s.retry_count, 0) as retry_count, s.review_status::VARCHAR
    FROM stops s
    JOIN routes r ON s.route_id = r.id
    LEFT JOIN users u ON r.driver_id = u.id
    WHERE s.status = 'failed'
      AND s.record_status = 'A'
      AND s.retry_status IN ('pending', 'retried')
      AND s.retry_status != 'permanently_failed'
    ORDER BY s.failed_at DESC;
END;
$$ LANGUAGE plpgsql;
