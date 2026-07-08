-- Phase 7 Updates for RouteDash

CREATE OR REPLACE FUNCTION update_stop_status_function(
    p_stop_id INTEGER,
    p_status VARCHAR,
    p_failure_reason VARCHAR DEFAULT NULL
)
RETURNS BOOLEAN AS $$
BEGIN
    IF p_status = 'failed' THEN
        UPDATE stops
        SET status = p_status,
            failed_at = NOW(),
            retry_count = COALESCE(retry_count, 0) + 1,
            failure_reason = p_failure_reason,
            retry_status = 'pending',
            review_status = 'pending'
        WHERE id = p_stop_id AND record_status = 'A';
    ELSE
        UPDATE stops
        SET status = p_status,
            failed_at = NULL,
            failure_reason = NULL
        WHERE id = p_stop_id AND record_status = 'A';
    END IF;

    RETURN TRUE;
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
    v_date DATE := CURRENT_DATE + INTERVAL '1 day'; -- Retry tomorrow
BEGIN
    -- Create new route for tomorrow
    INSERT INTO routes (driver_id, date, status, record_status, created_by)
    VALUES (NULL, v_date, 'planned', 'A', p_created_by)
    RETURNING id INTO v_new_route_id;

    -- Copy failed stops to new route
    FOREACH v_stop_id IN ARRAY p_failed_stop_ids
    LOOP
        INSERT INTO stops (
            route_id, address, lat, lng, contact_name, package_id, 
            package_description, priority, status, record_status, 
            retry_status, review_status, retry_count, failure_reason, failed_at
        )
        SELECT 
            v_new_route_id, address, lat, lng, contact_name, package_id, 
            package_description, priority, 'pending', 'A', 
            'pending', 'pending', 0, NULL, NULL -- Reset for the new stop
        FROM stops WHERE id = v_stop_id;

        -- Mark original stop as retried
        UPDATE stops SET retry_status = 'retried' WHERE id = v_stop_id;
    END LOOP;

    RETURN v_new_route_id;
END;
$$ LANGUAGE plpgsql;
