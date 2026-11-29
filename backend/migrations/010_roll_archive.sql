CREATE TABLE rolls (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    accession text NOT NULL UNIQUE,
    score_name text NOT NULL,
    stock_length_mm double precision NOT NULL CHECK (stock_length_mm BETWEEN 80 AND 200000),
    tracks integer NOT NULL CHECK (tracks BETWEEN 2 AND 96),
    duration_ms integer NOT NULL CHECK (duration_ms BETWEEN 1000 AND 3600000),
    hole_mm double precision NOT NULL CHECK (hole_mm BETWEEN 0.5 AND 5),
    survey_revision integer NOT NULL DEFAULT 0 CHECK (survey_revision >= 0),
    state text NOT NULL DEFAULT 'open' CHECK (state IN ('open', 'released'))
);
