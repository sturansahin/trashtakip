-- Persist driver operational status for production.
-- Run once after backing up production data.

USE akilli_belediye;

ALTER TABLE Drivers
    ADD COLUMN status ENUM('available', 'busy', 'inactive') NOT NULL DEFAULT 'available'
        COMMENT 'Operational driver state' AFTER is_active,
    ADD COLUMN updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
        AFTER created_at,
    ADD INDEX idx_driver_status (status);

-- Backfill the live state from existing assignments.
UPDATE Drivers d
SET d.status = CASE
    WHEN d.is_active = FALSE THEN 'inactive'
    WHEN EXISTS (
        SELECT 1
        FROM Assignments a
        WHERE a.driver_id = d.driver_id
          AND a.status = 'in_progress'
    ) THEN 'busy'
    ELSE 'available'
END;

-- Post-migration diagnostics. This result set should be empty.
SELECT d.driver_id, d.name, d.status
FROM Drivers d
WHERE d.status = 'available'
  AND EXISTS (
      SELECT 1
      FROM Assignments a
      WHERE a.driver_id = d.driver_id
        AND a.status = 'in_progress'
  );
