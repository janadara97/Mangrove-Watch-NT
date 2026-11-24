CREATE SCHEMA IF NOT EXISTS ops;

-- One row per Slurm job task (e.g. job 36, task 2 = "36_2"), copied from sacct
CREATE TABLE IF NOT EXISTS ops.processing_run (
    job_id        text NOT NULL,         -- 36_2
    step          text NOT NULL,         -- job name, e.g. step9
    state         text NOT NULL,         -- COMPLETED, FAILED, TIMEOUT ...
    exit_code     text,                  -- 0:0 = success
    submitted_at  timestamptz NOT NULL,
    started_at    timestamptz,           -- empty if it never started
    ended_at      timestamptz,
    seconds       integer,               -- run time
    node          text,                  -- c1, c2
    cpus          integer,
    synced_at     timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (job_id, submitted_at)   -- job numbers restart if the cluster is rebuilt
);
