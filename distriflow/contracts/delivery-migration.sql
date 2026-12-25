-- Reference DDL for 20261203_07 -> 20261203_08.
-- Apply through Alembic (upgrade head), not alongside it a second time.
ALTER TABLE outbound_requests ADD COLUMN destination_arrived_at TIMESTAMP WITH TIME ZONE;
ALTER TABLE outbound_requests ADD COLUMN destination_arrived_by VARCHAR REFERENCES users(id);
ALTER TABLE outbound_requests ADD COLUMN delivered_at TIMESTAMP WITH TIME ZONE;
ALTER TABLE outbound_requests ADD COLUMN delivered_by VARCHAR REFERENCES users(id);
ALTER TABLE outbound_requests ADD COLUMN received_at TIMESTAMP WITH TIME ZONE;
ALTER TABLE outbound_requests ADD COLUMN received_by VARCHAR REFERENCES users(id);
ALTER TABLE outbound_requests ADD CONSTRAINT ck_delivery_arrival_actor CHECK ((destination_arrived_at IS NULL) = (destination_arrived_by IS NULL));
ALTER TABLE outbound_requests ADD CONSTRAINT ck_delivery_delivered_actor CHECK ((delivered_at IS NULL) = (delivered_by IS NULL));
ALTER TABLE outbound_requests ADD CONSTRAINT ck_delivery_received_actor CHECK ((received_at IS NULL) = (received_by IS NULL));
ALTER TABLE outbound_requests ADD CONSTRAINT ck_delivery_arrival_first CHECK (delivered_at IS NULL OR (destination_arrived_at IS NOT NULL AND delivered_at >= destination_arrived_at));
ALTER TABLE outbound_requests ADD CONSTRAINT ck_delivery_received_last CHECK (received_at IS NULL OR (delivered_at IS NOT NULL AND received_at >= delivered_at));
