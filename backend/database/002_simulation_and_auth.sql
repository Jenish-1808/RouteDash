-- RouteDash: simulation resume fix
-- Run against your PostgreSQL database:
--   psql -U <user> -d <dbname> -f database/002_simulation_and_auth.sql

CREATE OR REPLACE FUNCTION public.resume_driver_simulation_function(p_route_id integer)
RETURNS boolean
LANGUAGE plpgsql
AS $function$
BEGIN
    UPDATE driver_simulations
    SET is_paused = FALSE,
        current_index = current_index + 1
    WHERE route_id = p_route_id;

    RETURN TRUE;
END;
$function$;
