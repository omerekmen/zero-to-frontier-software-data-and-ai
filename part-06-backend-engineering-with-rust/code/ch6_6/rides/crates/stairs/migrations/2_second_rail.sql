-- Every courier gets a number, and there is room for it. Nobody has to use it yet. We promise that
-- new rows are right (NOT VALID), and look at the old ones later. So this only takes a moment.
ALTER TABLE couriers ADD COLUMN number integer GENERATED ALWAYS AS IDENTITY UNIQUE;
ALTER TABLE deliveries ADD COLUMN carrier integer;
ALTER TABLE deliveries
    ADD CONSTRAINT we_know_him FOREIGN KEY (carrier) REFERENCES couriers (number) NOT VALID;
