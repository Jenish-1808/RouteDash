ALTER TABLE users ADD COLUMN IF NOT EXISTS warehouse_id INTEGER REFERENCES warehouses(id) NULL;

CREATE OR REPLACE FUNCTION get_user_by_email(p_email VARCHAR)
RETURNS TABLE (
    id INTEGER,
    email VARCHAR,
    password VARCHAR,
    full_name VARCHAR,
    role VARCHAR,
    is_available BOOLEAN,
    availability_status VARCHAR,
    current_lat DECIMAL,
    current_lng DECIMAL,
    is_active BOOLEAN,
    warehouse_id INTEGER
) AS $$
BEGIN
    RETURN QUERY
    SELECT u.id, u.email, u.password, u.full_name, u.role, u.is_available, u.availability_status, u.current_lat, u.current_lng, u.is_active, u.warehouse_id
    FROM users u
    WHERE u.email = p_email AND u.is_active = TRUE;
END;
$$ LANGUAGE plpgsql;
