-- Phase 9 & 11 Updates for RouteDash

CREATE TABLE IF NOT EXISTS warehouses (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    address TEXT NOT NULL,
    lat DECIMAL(10, 6) NOT NULL,
    lng DECIMAL(10, 6) NOT NULL,
    record_status VARCHAR(1) DEFAULT 'A',
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

ALTER TABLE routes ADD COLUMN IF NOT EXISTS warehouse_id INTEGER REFERENCES warehouses(id) NULL;

-- Function to create a warehouse
CREATE OR REPLACE FUNCTION create_warehouse_function(
    p_name VARCHAR,
    p_address VARCHAR,
    p_lat DECIMAL,
    p_lng DECIMAL
) RETURNS INTEGER AS $$
DECLARE
    v_new_id INTEGER;
BEGIN
    INSERT INTO warehouses (name, address, lat, lng)
    VALUES (p_name, p_address, p_lat, p_lng)
    RETURNING id INTO v_new_id;
    RETURN v_new_id;
END;
$$ LANGUAGE plpgsql;

-- Function to get all warehouses
CREATE OR REPLACE FUNCTION get_all_warehouses_function()
RETURNS TABLE (
    id INTEGER,
    name VARCHAR,
    address TEXT,
    lat DECIMAL,
    lng DECIMAL
) AS $$
BEGIN
    RETURN QUERY
    SELECT w.id, w.name, w.address, w.lat, w.lng
    FROM warehouses w
    WHERE w.record_status = 'A'
    ORDER BY w.id ASC;
END;
$$ LANGUAGE plpgsql;

-- Function to get warehouse by ID
CREATE OR REPLACE FUNCTION get_warehouse_by_id_function(p_id INTEGER)
RETURNS TABLE (
    id INTEGER,
    name VARCHAR,
    address TEXT,
    lat DECIMAL,
    lng DECIMAL
) AS $$
BEGIN
    RETURN QUERY
    SELECT w.id, w.name, w.address, w.lat, w.lng
    FROM warehouses w
    WHERE w.id = p_id AND w.record_status = 'A';
END;
$$ LANGUAGE plpgsql;

-- Function to delete a warehouse
CREATE OR REPLACE FUNCTION delete_warehouse_function(p_id INTEGER)
RETURNS VOID AS $$
BEGIN
    UPDATE warehouses
    SET record_status = 'D', updated_at = NOW()
    WHERE id = p_id;
END;
$$ LANGUAGE plpgsql;

-- Function to find nearest warehouse for a given coordinate
CREATE OR REPLACE FUNCTION find_nearest_warehouse_function(p_lat DECIMAL, p_lng DECIMAL)
RETURNS INTEGER AS $$
DECLARE
    v_warehouse_id INTEGER;
BEGIN
    SELECT id INTO v_warehouse_id
    FROM warehouses
    WHERE record_status = 'A'
    ORDER BY (
        6371 * acos(
            cos(radians(p_lat)) * cos(radians(lat)) *
            cos(radians(lng) - radians(p_lng)) +
            sin(radians(p_lat)) * sin(radians(lat))
        )
    ) ASC
    LIMIT 1;
    
    RETURN v_warehouse_id;
END;
$$ LANGUAGE plpgsql;

-- Make sure create_route_function can accept warehouse_id if we change it, but it's simpler to just UPDATE it.
CREATE OR REPLACE FUNCTION update_route_warehouse_function(p_route_id INTEGER, p_warehouse_id INTEGER)
RETURNS VOID AS $$
BEGIN
    UPDATE routes SET warehouse_id = p_warehouse_id, updated_at = NOW() WHERE id = p_route_id;
END;
$$ LANGUAGE plpgsql;
