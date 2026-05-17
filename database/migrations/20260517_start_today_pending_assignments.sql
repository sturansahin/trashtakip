-- Optional data repair for assignments created before the new flow.
-- Starts today's pending assignments when their truck and driver are available.

USE akilli_belediye;

UPDATE Assignments a
JOIN Trucks t ON t.truck_id = a.truck_id
JOIN Drivers d ON d.driver_id = a.driver_id
LEFT JOIN Assignments busy_truck
       ON busy_truck.truck_id = a.truck_id
      AND busy_truck.status = 'in_progress'
      AND busy_truck.assignment_id <> a.assignment_id
LEFT JOIN Assignments busy_driver
       ON busy_driver.driver_id = a.driver_id
      AND busy_driver.assignment_date = a.assignment_date
      AND busy_driver.status = 'in_progress'
      AND busy_driver.assignment_id <> a.assignment_id
SET a.status = 'in_progress',
    t.status = 'active'
WHERE a.status = 'pending'
  AND a.assignment_date = CURDATE()
  AND t.status = 'idle'
  AND d.is_active = TRUE
  AND busy_truck.assignment_id IS NULL
  AND busy_driver.assignment_id IS NULL;
