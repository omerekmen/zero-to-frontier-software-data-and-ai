-- Nobody needs the names any more. Now the number is the key, and there can be a second Rui.
ALTER TABLE deliveries DROP COLUMN courier;
ALTER TABLE couriers DROP CONSTRAINT couriers_pkey;
ALTER TABLE couriers ADD PRIMARY KEY (number);
