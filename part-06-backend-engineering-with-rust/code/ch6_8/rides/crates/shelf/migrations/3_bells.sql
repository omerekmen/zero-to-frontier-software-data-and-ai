-- Whoever changes something, and with whichever program: the table itself rings. The bell carries the
-- number of the guest whose page is wrong now. It only rings if the change is stored.
CREATE FUNCTION ring() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF tg_table_name = 'things' THEN
        PERFORM pg_notify('changed', guest::text)
        FROM rides WHERE ride IN (new.ride, old.ride);
    ELSIF tg_table_name = 'deliveries' THEN
        PERFORM pg_notify('changed', guest::text)
        FROM things JOIN rides USING (ride) WHERE thing IN (new.thing, old.thing);
    ELSE
        PERFORM pg_notify('changed', guest::text)
        FROM (VALUES (new.guest), (old.guest)) AS both_of_them (guest) WHERE guest IS NOT NULL;
    END IF;
    RETURN NULL;
END $$;

CREATE TRIGGER things_ring AFTER INSERT OR UPDATE OR DELETE ON things
    FOR EACH ROW EXECUTE FUNCTION ring();
CREATE TRIGGER deliveries_ring AFTER INSERT OR UPDATE OR DELETE ON deliveries
    FOR EACH ROW EXECUTE FUNCTION ring();
-- A new ride or a new guest changes no page. Nothing was left there yet.
CREATE TRIGGER rides_ring AFTER UPDATE OR DELETE ON rides
    FOR EACH ROW EXECUTE FUNCTION ring();
CREATE TRIGGER guests_ring AFTER UPDATE OR DELETE ON guests
    FOR EACH ROW EXECUTE FUNCTION ring();
