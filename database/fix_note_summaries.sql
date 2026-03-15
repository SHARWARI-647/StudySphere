-- Fix: note_summaries / note_quizzes missing or wrong structure
-- Run against studysphere: mysql -u root -p studysphere < database/fix_note_summaries.sql

USE studysphere;

-- note_summaries
CREATE TABLE IF NOT EXISTS note_summaries (
    note_id INT PRIMARY KEY,
    summary MEDIUMTEXT NOT NULL,
    generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (note_id) REFERENCES notes(id) ON DELETE CASCADE
);
ALTER TABLE note_summaries ADD COLUMN summary MEDIUMTEXT NOT NULL DEFAULT '';

-- note_quizzes (quiz-from-notes)
CREATE TABLE IF NOT EXISTS note_quizzes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    note_id INT NOT NULL,
    question TEXT NOT NULL,
    answer TEXT NOT NULL,
    FOREIGN KEY (note_id) REFERENCES notes(id) ON DELETE CASCADE
);
