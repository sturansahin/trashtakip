-- Allow one truck/driver team to handle multiple routes on the same day.
-- Keeps lookup indexes, removes uniqueness from truck/date and driver/date.

USE akilli_belediye;

CREATE INDEX idx_truck_fk ON Assignments (truck_id);

DROP INDEX idx_driver_active_date ON Assignments;
DROP INDEX idx_truck_date ON Assignments;

CREATE INDEX idx_driver_active_date ON Assignments (driver_id, active_driver_date);
CREATE INDEX idx_truck_date ON Assignments (truck_id, assignment_date);
