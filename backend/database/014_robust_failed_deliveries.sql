-- 1. Add column to track lineage of failed stops
ALTER TABLE stops ADD COLUMN IF NOT EXISTS original_failed_stop_id INTEGER REFERENCES stops(id) ON DELETE SET NULL;

-- 2. Update update_stop_status_function to handle resolutions
CREATE OR REPLACE FUNCTION update_stop_status_function(
    p_stop_id INTEGER,
    p_status VARCHAR,
    p_failure_reason VARCHAR DEFAULT NULL
)
RETURNS BOOLEAN AS $$
DECLARE
    v_orig_id INTEGER;
    v_curr_id INTEGER;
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

        -- If successfully delivered, resolve the entire chain of failed stops
        IF p_status = 'delivered' THEN
            SELECT original_failed_stop_id INTO v_orig_id FROM stops WHERE id = p_stop_id;
            v_curr_id := v_orig_id;
            WHILE v_curr_id IS NOT NULL LOOP
                UPDATE stops SET retry_status = 'resolved' WHERE id = v_curr_id;
                SELECT original_failed_stop_id INTO v_curr_id FROM stops WHERE id = v_curr_id;
            END LOOP;
        END IF;
    END IF;

    RETURN TRUE;
END;
$$ LANGUAGE plpgsql;

-- 3. Update create_retry_route_from_failed to link original_failed_stop_id and inherit retry_count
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
            retry_status, review_status, retry_count, failure_reason, failed_at,
            original_failed_stop_id
        )
        SELECT 
            v_new_route_id, address, lat, lng, contact_name, package_id, 
            package_description, priority, 'pending', 'A', 
            'pending', 'pending', COALESCE(retry_count, 0), NULL, NULL,
            v_stop_id -- Link back to the stop that failed
        FROM stops WHERE id = v_stop_id;

        -- Mark original stop as retried
        UPDATE stops SET retry_status = 'retried' WHERE id = v_stop_id;
    END LOOP;

    RETURN v_new_route_id;
END;
$$ LANGUAGE plpgsql;

-- 4. Update get_failed_deliveries to only show pending (not retried)
CREATE OR REPLACE FUNCTION public.get_failed_deliveries()
 RETURNS TABLE(id integer, route_id integer, address character varying, contact_name character varying, package_id character varying, priority integer, failed_at timestamp without time zone, retry_status character varying, driver_name character varying, failure_reason character varying, retry_count integer, review_status character varying)
 LANGUAGE plpgsql
AS $function$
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
      AND s.retry_status = 'pending' -- Only show those that haven't been retried yet!
    ORDER BY s.failed_at DESC;
END;
$function$
