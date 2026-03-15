-- Collaborative whiteboard: one canvas state per study room (room_id) or general (0)
USE studysphere;

CREATE TABLE IF NOT EXISTS whiteboard_data (
    room_id INT NOT NULL DEFAULT 0,
    data LONGTEXT,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (room_id)
);
