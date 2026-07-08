-- Add warehouse update function
CREATE OR REPLACE FUNCTION update_warehouse_function(
    p_id INTEGER,
    p_name VARCHAR,
    p_address VARCHAR,
    p_lat DECIMAL,
    p_lng DECIMAL
) RETURNS VOID AS $$
BEGIN
    UPDATE warehouses
    SET name = p_name,
        address = p_address,
        lat = p_lat,
        lng = p_lng,
        updated_at = NOW()
    WHERE id = p_id;
END;
$$ LANGUAGE plpgsql;

-- Add permanently fail stop function
CREATE OR REPLACE FUNCTION mark_stop_permanently_failed(p_stop_id INTEGER)
RETURNS VOID AS $$
BEGIN
    UPDATE stops
    SET retry_status = 'permanently_failed',
        updated_at = NOW()
    WHERE id = p_stop_id;
END;
$$ LANGUAGE plpgsql;
