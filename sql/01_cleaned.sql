-- One row per year, code and measure, exactly as published.
CREATE OR REPLACE VIEW activity AS
SELECT year, code, measure, value
FROM read_csv(
    'data/published/activity.csv',
    header = true,
    columns = {'year': 'VARCHAR', 'code': 'VARCHAR', 'measure': 'VARCHAR', 'value': 'DOUBLE'}
);

-- One row per year and code. Years are financial years: 2012-13 is April 2012 to March 2013.
CREATE OR REPLACE VIEW yearly AS
SELECT
    year,
    code,
    max(value) FILTER (measure = 'episodes') AS episodes,
    max(value) FILTER (measure = 'admissions') AS admissions,
    max(value) FILTER (measure = 'emergency') AS emergency,
    max(value) FILTER (measure = 'waiting_list') AS waiting_list,
    max(value) FILTER (measure = 'planned') AS planned,
    max(value) FILTER (measure = 'other_method') AS other_method,
    max(value) FILTER (measure = 'day_cases') AS day_cases,
    max(value) FILTER (measure = 'bed_days') AS bed_days,
    max(value) FILTER (measure = 'mean_stay_days') AS mean_stay_days,
    max(value) FILTER (measure = 'median_stay_days') AS median_stay_days,
    max(value) FILTER (measure = 'mean_age') AS mean_age
FROM activity
GROUP BY year, code;

-- The published age bands have different widths, so they are joined into ten-year groups.
-- NHS England counts age by episode of care, not by admission.
CREATE OR REPLACE VIEW episodes_by_age AS
SELECT
    year,
    code,
    CASE WHEN start_age >= 60 THEN 60 ELSE start_age // 10 * 10 END AS group_start,
    sum(value) AS episodes
FROM (
    SELECT *, CAST(regexp_extract(measure, '^age_(\d+)', 1) AS INTEGER) AS start_age
    FROM activity
    WHERE measure LIKE 'age_%'
)
GROUP BY year, code, group_start;
