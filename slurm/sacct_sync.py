import os
import subprocess

import psycopg2
from dotenv import load_dotenv

# Copies Slurm's job history (sacct) into PostGIS: ops.processing_run.
# Re-running is safe: existing jobs are updated, not duplicated.
# Run on the login node:
#   docker exec -e PG_HOST=host.docker.internal slurmctld \
#       /opt/envs/mangrove/bin/python /opt/mangrove-watch/slurm/sacct_sync.py
SINCE = "2026-11-01"  # copy jobs from this date on
FIELDS = "JobID,JobName,State,ExitCode,Submit,Start,End,ElapsedRaw,NodeList,AllocCPUS"

# 1. Ask Slurm for the job history: one line per task, fields split by |
command = [
    "sacct",
    "--allocations",  # one line per task (skip the .batch parts)
    "--parsable2",  # fields split by |
    "--noheader",
    "--starttime",
    SINCE,
    "--format=" + FIELDS,
]
result = subprocess.run(command, capture_output=True, text=True, check=True)
lines = result.stdout.strip().splitlines()
print("Jobs from sacct:", len(lines))


# 2. sacct writes "Unknown" or "None" for times that didn't happen
def to_time(text):
    if text in ("Unknown", "None", ""):
        return None
    return text


# 3. Connect to PostGIS
load_dotenv()
conn = psycopg2.connect(
    host=os.getenv("PG_HOST"),
    port=os.getenv("PG_PORT"),
    dbname=os.getenv("PG_DB"),
    user=os.getenv("PG_USER"),
    password=os.getenv("PG_PASSWORD"),
)
cursor = conn.cursor()

sql = """
INSERT INTO ops.processing_run
    (job_id, step, state, exit_code, submitted_at, started_at, ended_at,
     seconds, node, cpus)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
ON CONFLICT (job_id, submitted_at) DO UPDATE SET
    state      = EXCLUDED.state,
    exit_code  = EXCLUDED.exit_code,
    started_at = EXCLUDED.started_at,
    ended_at   = EXCLUDED.ended_at,
    seconds    = EXCLUDED.seconds,
    node       = EXCLUDED.node,
    synced_at  = now()
"""

# 4. One line from sacct = one row in the table
for line in lines:
    fields = line.split("|")
    job_id = fields[0]
    step = fields[1]
    state = fields[2].split()[0]  # "CANCELLED by 0" -> "CANCELLED"
    exit_code = fields[3]
    submitted = fields[4]
    started = to_time(fields[5])
    ended = to_time(fields[6])
    seconds = int(fields[7])
    node = fields[8]
    cpus = int(fields[9])
    row = (
        job_id,
        step,
        state,
        exit_code,
        submitted,
        started,
        ended,
        seconds,
        node,
        cpus,
    )
    cursor.execute(sql, row)

conn.commit()
cursor.close()
conn.close()
print("Saved", len(lines), "jobs to ops.processing_run")
