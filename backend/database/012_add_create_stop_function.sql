-- Add create_stop_function to properly handle package_id parameter
-- Auto-generates package_id if not provided
CREATE OR REPLACE FUNCTION create_stop_function(
    p_route_id INTEGER,
    p_address VARCHAR,
    p_lat DECIMAL,
    p_lng DECIMAL,
    p_contact_name VARCHAR DEFAULT NULL,
    p_package_id VARCHAR DEFAULT NULL,
    p_package_description VARCHAR DEFAULT NULL,
    p_priority INTEGER DEFAULT 3
) RETURNS INTEGER AS $$
DECLARE
    v_stop_id INTEGER;
    v_count INTEGER;
    v_final_package_id VARCHAR;
BEGIN
    -- Auto-generate package_id if not provided
    IF p_package_id IS NULL OR p_package_id = '' THEN
        SELECT COUNT(*)
        INTO v_count
        FROM stops
        WHERE route_id = p_route_id AND record_status = 'A';

        v_final_package_id := 'PKG-' || p_route_id || '-' || LPAD((v_count + 1)::TEXT, 3, '0');
    ELSE
        v_final_package_id := p_package_id;
    END IF;

    INSERT INTO stops (
        route_id, address, lat, lng, contact_name, package_id,
        package_description, priority, status, record_status
    )
    VALUES (
        p_route_id, p_address, p_lat, p_lng, p_contact_name, v_final_package_id,
        p_package_description, p_priority, 'pending', 'A'
    )
    RETURNING id INTO v_stop_id;

    RETURN v_stop_id;
END;
$$ LANGUAGE plpgsql;
