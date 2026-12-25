-- Elective admissions are booked in advance. NHS England splits them into "waiting list" and
-- "planned"; the story adds them together.
CREATE OR REPLACE VIEW trend AS
SELECT
    year,
    code,
    admissions,
    emergency,
    waiting_list + planned AS elective,
    other_method,
    emergency / admissions AS emergency_share,
    day_cases,
    bed_days,
    mean_stay_days,
    median_stay_days
FROM yearly;

-- Every condition starts at 100 in the first year, so that trends can share one scale.
CREATE OR REPLACE VIEW trend_index AS
SELECT
    year,
    code,
    100 * admissions / first_value(admissions) OVER by_code AS admissions_index,
    100 * emergency / first_value(emergency) OVER by_code AS emergency_index
FROM yearly
WHERE code IN ('ALL', 'D57', 'E84')
WINDOW by_code AS (PARTITION BY code ORDER BY year);

-- Share of episodes in each age group.
CREATE OR REPLACE VIEW age_profile AS
SELECT
    year,
    code,
    group_start,
    CASE
        WHEN group_start = 60 THEN '60+'
        ELSE group_start || '-' || (group_start + 9)
    END AS age_group,
    episodes,
    episodes / sum(episodes) OVER (PARTITION BY year, code) AS share
FROM episodes_by_age
WHERE code IN ('ALL', 'D57', 'D57.0');

-- Share of episodes in each tenth of areas. Decile 1 is the most deprived. Published from 2024-25.
CREATE OR REPLACE VIEW deprivation AS
SELECT
    year,
    code,
    CAST(replace(measure, 'decile_', '') AS INTEGER) AS decile,
    value AS episodes,
    value / sum(value) OVER (PARTITION BY year, code) AS share
FROM activity
WHERE measure LIKE 'decile_%' AND code IN ('ALL', 'D57');

-- The published study used codes D57.0 and D57.1 only, so this adds the same two.
CREATE OR REPLACE VIEW study_codes AS
SELECT year, sum(admissions) AS admissions, sum(emergency) AS emergency
FROM yearly
WHERE code IN ('D57.0', 'D57.1')
GROUP BY year;
