-- Track exactly one active delivery stop (fixes duplicate cards for nearby stops)
ALTER TABLE driver_simulations
ADD COLUMN IF NOT EXISTS active_stop_id INTEGER;

CREATE OR REPLACE FUNCTION public.resume_driver_simulation_function(p_route_id integer)
RETURNS boolean
LANGUAGE plpgsql
AS $function$
BEGIN
    UPDATE driver_simulations
    SET is_paused = FALSE,
        current_index = current_index + 1,
        active_stop_id = NULL
    WHERE route_id = p_route_id;

    RETURN TRUE;
END;
$function$;

CREATE OR REPLACE FUNCTION public.pause_driver_simulation_function(p_route_id integer)
RETURNS boolean
LANGUAGE plpgsql
AS $function$
BEGIN
    UPDATE driver_simulations
    SET is_paused = TRUE
    WHERE route_id = p_route_id;

    RETURN TRUE;
END;
$function$;
