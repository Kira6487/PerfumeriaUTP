-- PostgreSQL executes triggers with the same timing/event alphabetically.
-- The close-reservation trigger must run after registrar_salida_stock(),
-- otherwise a one-line approved reservation is closed before stock is deducted.

do $$
begin
    if exists (
        select 1
        from pg_trigger
        where tgname = 'trg_cerrar_reserva_si_entregada'
          and tgrelid = 'public.salida_d'::regclass
    ) then
        alter trigger trg_cerrar_reserva_si_entregada
        on public.salida_d
        rename to trg_z_cerrar_reserva_si_entregada;
    end if;
end $$;
