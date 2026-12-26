-- rides has one row per recorded local hour. Missing hours remain unknown.
CREATE VIEW by_month AS
WITH totals AS (
  SELECT substr(day,1,7) AS month, COUNT(*) AS observed_hours,
         SUM(casual) AS casual, SUM(registered) AS registered, SUM(rides) AS rides
  FROM rides GROUP BY 1
), rates AS (
  SELECT *, 1.0 * rides / observed_hours AS per_hour FROM totals
), changes AS (
  SELECT *, LAG(per_hour,12) OVER (ORDER BY month) AS prior_year_hourly FROM rates
)
SELECT month, observed_hours, casual, registered, rides, ROUND(per_hour,2) AS rides_per_hour,
       ROUND(100.0 * (per_hour / NULLIF(prior_year_hourly,0) - 1),2) AS yoy_pct
FROM changes ORDER BY month;

CREATE VIEW hourly_profile AS
SELECT yr, day_type, hour, COUNT(*) AS observations, SUM(casual) AS casual,
       SUM(registered) AS registered, SUM(rides) AS rides, ROUND(AVG(rides),2) AS mean_rides
FROM rides GROUP BY yr, day_type, hour ORDER BY yr, day_type, hour;

-- Compare all 22 same-day three-hour windows on equal footing.
-- Every eligible day must have all 24 distinct local hour labels.
CREATE VIEW eligible AS
SELECT r.* FROM rides r
JOIN (SELECT day FROM rides GROUP BY day HAVING COUNT(*)=24) d USING(day);

CREATE VIEW candidates AS
WITH volume AS (
  SELECT day_type AS segment, hour, SUM(rides) AS rides
  FROM eligible WHERE yr=2011 GROUP BY day_type, hour
  UNION ALL
  SELECT 'All days', hour, SUM(rides) FROM eligible WHERE yr=2011 GROUP BY hour
), windows AS (
  SELECT segment, hour AS start_hour,
         SUM(rides) OVER (PARTITION BY segment ORDER BY hour
                          ROWS BETWEEN CURRENT ROW AND 2 FOLLOWING) AS covered
  FROM volume
)
SELECT *, ROW_NUMBER() OVER (PARTITION BY segment ORDER BY covered DESC, start_hour) AS priority
FROM windows WHERE start_hour<=21;

-- Freeze the winning starts before scoring 2012. Each method gets three hours per day.
CREATE VIEW scores AS
WITH winners AS (SELECT segment, start_hour FROM candidates WHERE priority=1)
SELECT r.day, r.day_type, a.start_hour AS fixed_start, b.start_hour AS tailored_start,
       SUM(r.rides) AS total,
       SUM(CASE WHEN r.hour BETWEEN a.start_hour AND a.start_hour+2 THEN r.rides ELSE 0 END) AS fixed,
       SUM(CASE WHEN r.hour BETWEEN b.start_hour AND b.start_hour+2 THEN r.rides ELSE 0 END) AS tailored
FROM eligible r
JOIN winners a ON a.segment='All days'
JOIN winners b ON b.segment=r.day_type
WHERE r.yr=2012 GROUP BY r.day, r.day_type, a.start_hour, b.start_hour;

CREATE VIEW comparison AS
WITH summary AS (
  SELECT day_type AS segment, COUNT(*) AS days, SUM(total) AS total, SUM(fixed) AS fixed,
         SUM(tailored) AS tailored, SUM(tailored>fixed) AS days_ahead
  FROM scores GROUP BY day_type
  UNION ALL
  SELECT 'All days', COUNT(*), SUM(total), SUM(fixed), SUM(tailored), SUM(tailored>fixed)
  FROM scores
)
SELECT *, tailored-fixed AS difference, ROUND(100.0*fixed/total,3) AS fixed_pct,
       ROUND(100.0*tailored/total,3) AS tailored_pct,
       ROUND(100.0*(tailored-fixed)/total,3) AS change_pp
FROM summary;

-- A positive overall difference can hide poor results in individual months.
CREATE VIEW monthly_test AS
SELECT substr(day,1,7) AS month, COUNT(*) AS complete_days, SUM(total) AS rides,
       SUM(fixed) AS fixed, SUM(tailored) AS tailored, SUM(tailored-fixed) AS difference,
       SUM(day_type='Weekend or holiday') AS weekend_holiday_days,
       SUM(tailored>fixed) AS days_ahead
FROM scores GROUP BY 1 ORDER BY month;
