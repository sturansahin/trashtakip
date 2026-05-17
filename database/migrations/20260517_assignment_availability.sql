-- Assignment availability hardening for MySQL 8.0.
-- Run once after backing up production data.

USE akilli_belediye;

-- Keep only one active-like assignment per driver/day.
-- If a driver has an in-progress task and an older pending duplicate, cancel
-- the duplicate so new unique constraints can be applied.
UPDATE Assignments a
JOIN (
    SELECT assignment_id,
           ROW_NUMBER() OVER (
               PARTITION BY driver_id, assignment_date
               ORDER BY FIELD(status, 'in_progress', 'pending'), assignment_id
           ) AS keep_rank
    FROM Assignments
    WHERE status IN ('pending', 'in_progress')
) ranked ON ranked.assignment_id = a.assignment_id
SET a.status = 'cancelled'
WHERE ranked.keep_rank > 1;

-- Truck.status is the live operational state. It should be active only when
-- at least one assignment is in progress.
UPDATE Trucks t
SET t.status = 'active'
WHERE t.status NOT IN ('maintenance', 'broken')
  AND EXISTS (
      SELECT 1
      FROM Assignments a
      WHERE a.truck_id = t.truck_id
        AND a.status = 'in_progress'
  );

UPDATE Trucks t
SET t.status = 'idle'
WHERE t.status = 'active'
  AND NOT EXISTS (
      SELECT 1
      FROM Assignments a
      WHERE a.truck_id = t.truck_id
        AND a.status = 'in_progress'
  );

-- Enforce "one active-like assignment per driver/day" at database level.
ALTER TABLE Assignments
    ADD COLUMN active_driver_date DATE GENERATED ALWAYS AS (
        CASE WHEN status IN ('pending', 'in_progress') THEN assignment_date ELSE NULL END
    ) STORED,
    ADD UNIQUE INDEX idx_driver_active_date (driver_id, active_driver_date);

-- Post-migration diagnostics. Both result sets should be empty.
SELECT driver_id, assignment_date, COUNT(*) AS active_like_count
FROM Assignments
WHERE status IN ('pending', 'in_progress')
GROUP BY driver_id, assignment_date
HAVING COUNT(*) > 1;

SELECT t.truck_id, t.plate, t.status
FROM Trucks t
LEFT JOIN Assignments a
       ON a.truck_id = t.truck_id
      AND a.status = 'in_progress'
WHERE t.status = 'active'
  AND a.assignment_id IS NULL;
