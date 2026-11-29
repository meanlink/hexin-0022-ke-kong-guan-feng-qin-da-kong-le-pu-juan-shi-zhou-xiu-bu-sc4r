CREATE TABLE timing_anchors (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    roll_id bigint NOT NULL REFERENCES rolls(id),
    beat_ms integer NOT NULL CHECK (beat_ms >= 0),
    scan_mm double precision NOT NULL CHECK (scan_mm >= 0),
    source text NOT NULL CHECK (source IN ('pin', 'scan')),
    UNIQUE (roll_id, beat_ms)
);

CREATE TABLE tear_masks (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    roll_id bigint NOT NULL REFERENCES rolls(id),
    from_mm double precision NOT NULL CHECK (from_mm >= 0),
    to_mm double precision NOT NULL CHECK (to_mm > from_mm),
    first_track integer NOT NULL CHECK (first_track > 0),
    last_track integer NOT NULL CHECK (last_track >= first_track),
    note text NOT NULL,
    UNIQUE (roll_id, from_mm, to_mm, first_track, last_track)
);
