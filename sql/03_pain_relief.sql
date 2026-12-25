-- Hospital audits of pain relief within 30 minutes, read by hand from published reviews.
CREATE OR REPLACE VIEW pain_relief AS
SELECT
    *,
    regexp_replace(trust, ' \(.*\)$', '') AS trust_name
FROM read_csv(
    'data/published/pain_relief.csv',
    header = true,
    columns = {
        'trust': 'VARCHAR', 'patients': 'VARCHAR', 'route': 'VARCHAR', 'low': 'DOUBLE',
        'high': 'DOUBLE', 'shown': 'VARCHAR', 'audit_period': 'VARCHAR', 'used': 'VARCHAR',
        'page': 'INTEGER', 'phrase': 'VARCHAR', 'note': 'VARCHAR'
    }
);

CREATE OR REPLACE VIEW reviews AS
SELECT trust, visited, url
FROM read_csv(
    'data/published/reviews.csv',
    header = true,
    columns = {'trust': 'VARCHAR', 'visited': 'DATE', 'url': 'VARCHAR'}
);

-- Wide bands, because the audits are too different to rank or average.
-- Band 1 is 0 to 25%, 2 is over 25 to 50%, 3 is over 50 to 75%, and 4 is over 75%.
CREATE OR REPLACE VIEW pain_relief_bands AS
SELECT
    p.*,
    r.visited,
    r.url,
    greatest(1, ceil(p.high / 25))::INTEGER AS band
FROM pain_relief p
JOIN reviews r ON r.trust = p.trust_name
WHERE p.used = 'chart';
