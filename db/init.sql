CREATE EXTENSION IF NOT EXISTS postgis;

CREATE TABLE IF NOT EXISTS users (
  id SERIAL PRIMARY KEY,
  name  TEXT,
  email TEXT
);

INSERT INTO users (name, email) VALUES
  ('Alice','alice@example.com'),
  ('Bob','bob@example.com')
ON CONFLICT DO NOTHING;

CREATE TABLE IF NOT EXISTS geo_data (
  id   SERIAL PRIMARY KEY,
  name TEXT,
  geom geometry(Point, 4326)
);

INSERT INTO geo_data (name, geom) VALUES
  ('Tel Aviv',  ST_SetSRID(ST_MakePoint(34.7818, 32.0853), 4326)),
  ('Jerusalem', ST_SetSRID(ST_MakePoint(35.2137, 31.7683), 4326));



