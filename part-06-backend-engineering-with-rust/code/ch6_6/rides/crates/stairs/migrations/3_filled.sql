-- Before this, somebody fills all old rows, in small pieces. Here, we only look at them once more.
-- While we do this, everybody can go on reading and writing.
ALTER TABLE deliveries VALIDATE CONSTRAINT we_know_him;
