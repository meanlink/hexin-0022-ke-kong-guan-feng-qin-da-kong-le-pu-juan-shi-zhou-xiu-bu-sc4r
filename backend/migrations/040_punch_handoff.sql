CREATE TABLE punch_orders (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    calibration_id bigint NOT NULL REFERENCES roll_calibrations(id),
    reference text NOT NULL UNIQUE,
    state text NOT NULL DEFAULT 'draft' CHECK (state IN ('draft', 'signed')),
    operator_id bigint NOT NULL REFERENCES users(id),
    signed_by bigint REFERENCES users(id),
    signed_at timestamptz,
    CHECK ((state = 'signed') = (signed_by IS NOT NULL AND signed_at IS NOT NULL))
);

CREATE TABLE punch_positions (
    order_id bigint NOT NULL REFERENCES punch_orders(id),
    beat_ms integer NOT NULL CHECK (beat_ms >= 0),
    track integer NOT NULL CHECK (track > 0),
    center_mm double precision NOT NULL CHECK (center_mm >= 0),
    mask_id bigint REFERENCES tear_masks(id),
    PRIMARY KEY (order_id, beat_ms, track)
);
