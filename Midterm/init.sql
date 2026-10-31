
CREATE TABLE IF NOT EXISTS moods (
    id SERIAL PRIMARY KEY,
    mood VARCHAR(50) NOT NULL,
    zodiac VARCHAR(50) NOT NULL
);

INSERT INTO moods (mood, zodiac)
VALUES
    ('Happy', 'Taurus'),
    ('Calm', 'Leo');
