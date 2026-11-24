-- Two summary views for the reporting database (SQL Server, via the C# worker).
-- With results.v_area_by_year and results.v_change_by_year (004), the worker copies 4 views.

-- 1. Satellite images that passed or failed the quality check, per year
CREATE OR REPLACE VIEW ops.v_qa_summary AS
SELECT
    CAST(EXTRACT(YEAR FROM acquired) AS int) AS year,
    COUNT(*) AS scenes,
    SUM(CASE WHEN passed THEN 1 ELSE 0 END) AS passed,
    SUM(CASE WHEN passed THEN 0 ELSE 1 END) AS failed
FROM ops.qa_result
GROUP BY CAST(EXTRACT(YEAR FROM acquired) AS int)
ORDER BY year;

-- 2. Slurm jobs per pipeline step (test jobs not named step... are left out)
CREATE OR REPLACE VIEW ops.v_job_stats AS
SELECT
    step,
    COUNT(*) AS runs,
    SUM(CASE WHEN state IN ('COMPLETED', 'RUNNING', 'PENDING') THEN 0 ELSE 1 END) AS failed,
    ROUND(AVG(seconds), 1) AS avg_seconds,
    SUM(seconds * cpus) AS total_cpu_seconds,
    MAX(started_at) AS last_run
FROM ops.processing_run
WHERE step LIKE 'step%'
GROUP BY step
ORDER BY step;
