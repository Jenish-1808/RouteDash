CREATE OR REPLACE FUNCTION update_driver_availability_status(p_driver_id INTEGER, p_status VARCHAR)
RETURNS VOID AS $$
BEGIN
    UPDATE users 
    SET availability_status = p_status
    WHERE id = p_driver_id AND role = 'driver';
END;
$$ LANGUAGE plpgsql;
