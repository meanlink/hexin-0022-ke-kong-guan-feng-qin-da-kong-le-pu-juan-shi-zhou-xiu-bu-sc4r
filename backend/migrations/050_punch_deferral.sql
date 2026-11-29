ALTER TABLE punch_positions
    ADD COLUMN status text NOT NULL DEFAULT 'punch',
    ADD COLUMN defer_reason text,
    ADD COLUMN low_mm double precision,
    ADD COLUMN high_mm double precision;

UPDATE punch_positions SET status='masked' WHERE mask_id IS NOT NULL;

ALTER TABLE punch_positions
    ADD CONSTRAINT punch_positions_status_allowed
        CHECK (status IN ('punch', 'masked', 'deferred')),
    ADD CONSTRAINT punch_positions_mask_consistency
        CHECK ((status = 'masked') = (mask_id IS NOT NULL)),
    ADD CONSTRAINT punch_positions_defer_consistency
        CHECK ((status = 'deferred') = (defer_reason IS NOT NULL)),
    ADD CONSTRAINT punch_positions_defer_reason_allowed
        CHECK (defer_reason IN ('no_qualified_refit', 'tear_risk', 'edge_risk', 'clearance')),
    ADD CONSTRAINT punch_positions_range_order
        CHECK (low_mm IS NULL OR (high_mm IS NOT NULL AND low_mm <= high_mm));
