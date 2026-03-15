-- Add image support to discussions, replies, and group messages
USE studysphere;

ALTER TABLE discussions ADD COLUMN image_path VARCHAR(255) NULL DEFAULT NULL;
ALTER TABLE discussion_replies ADD COLUMN image_path VARCHAR(255) NULL DEFAULT NULL;
ALTER TABLE messages ADD COLUMN image_path VARCHAR(255) NULL DEFAULT NULL;
