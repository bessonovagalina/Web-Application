CREATE TABLE IF NOT EXISTS wanted_criminals (
    id SERIAL PRIMARY KEY,
    name VARCHAR(150),
    nickname VARCHAR(150) NOT NULL,
    reward NUMERIC(12, 2) NOT NULL CHECK (reward >= 0),
    latitude NUMERIC(9, 6),
    longitude NUMERIC(9, 6),
    location_note TEXT,
    difficulty INTEGER NOT NULL CHECK (difficulty BETWEEN 1 AND 10),
    armed BOOLEAN NOT NULL DEFAULT FALSE,
    has_crew BOOLEAN NOT NULL DEFAULT FALSE,
    escape_master BOOLEAN NOT NULL DEFAULT FALSE,
    CHECK (latitude IS NULL OR latitude BETWEEN -90 AND 90),
    CHECK (longitude IS NULL OR longitude BETWEEN -180 AND 180),
    CHECK ((latitude IS NULL AND longitude IS NULL) OR (latitude IS NOT NULL AND longitude IS NOT NULL))
);

CREATE TABLE IF NOT EXISTS hunt_logs (
    id SERIAL PRIMARY KEY,
    criminal_id INTEGER NOT NULL REFERENCES wanted_criminals(id),
    success BOOLEAN NOT NULL,
    notes TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO wanted_criminals (name, nickname, reward, latitude, longitude, location_note, difficulty, armed, has_crew, escape_master) VALUES
('Zara Voss', 'Nebula Ghost', 12000, 22.500000, -45.300000, NULL, 8, TRUE, FALSE, TRUE),
(NULL, 'Red Comet', 4500, NULL, NULL, 'Last seen near Mars Station', 4, TRUE, TRUE, FALSE),
('Kiro Tan', 'Void Walker', 25000, 10.250000, 80.750000, NULL, 10, TRUE, TRUE, TRUE),
('Mira Sol', 'Starlight Thief', 7500, NULL, NULL, 'Europa trading post', 6, FALSE, FALSE, TRUE),
('Dax Rell', 'Iron Fang', 9000, -15.000000, 100.500000, NULL, 7, TRUE, TRUE, FALSE);

INSERT INTO hunt_logs (criminal_id, success, notes) VALUES
(1, FALSE, 'Target vanished in nebula.'),
(1, FALSE, 'Tracking beacon lost.'),
(2, TRUE, 'Captured at Mars Station.'),
(2, FALSE, 'First attempt was unsuccessful.'),
(3, FALSE, 'Ambushed by the crew.'),
(3, FALSE, 'Target escaped through an asteroid field.'),
(4, TRUE, 'Captured without resistance.'),
(4, FALSE, 'Suspect escaped in a shuttle.'),
(5, FALSE, 'Ship damaged during pursuit.'),
(5, TRUE, 'Captured at the docking bay.');
