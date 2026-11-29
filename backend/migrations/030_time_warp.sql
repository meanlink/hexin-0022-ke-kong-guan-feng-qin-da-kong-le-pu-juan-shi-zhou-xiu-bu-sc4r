CREATE TABLE roll_calibrations (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    roll_id bigint NOT NULL REFERENCES rolls(id),
    revision integer NOT NULL CHECK (revision >= 0),
    job_id bigint UNIQUE NOT NULL REFERENCES jobs(id),
    state text NOT NULL DEFAULT 'queued'
        CHECK (state IN ('queued', 'usable', 'needs_survey', 'stale')),
    anchor_count integer,
    weighted_rmse_mm double precision CHECK (weighted_rmse_mm >= 0),
    largest_gap_ms integer CHECK (largest_gap_ms >= 0),
    issue text,
    UNIQUE (roll_id, revision)
);

CREATE TABLE warp_knots (
    calibration_id bigint NOT NULL REFERENCES roll_calibrations(id),
    beat_ms integer NOT NULL CHECK (beat_ms >= 0),
    scan_mm double precision NOT NULL CHECK (scan_mm >= 0),
    fitted_mm double precision NOT NULL CHECK (fitted_mm >= 0),
    weight integer NOT NULL CHECK (weight IN (1, 3)),
    PRIMARY KEY (calibration_id, beat_ms)
);
