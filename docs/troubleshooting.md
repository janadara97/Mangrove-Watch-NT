# Troubleshooting

Every real problem hit while building this, with the cause and the fix.

## Docker: "Cannot connect to the Docker daemon at unix:///.../.orbstack/run/docker.sock"

**When:** any `docker` command on the Mac (12 Nov 2026).

**Cause:** both OrbStack and Docker Desktop are installed. The Docker CLI talks to whichever one is the active "context" (here OrbStack), and OrbStack wasn't running.

**Fix:** start the engine the active context points to. This project uses OrbStack.

```bash
docker context ls     # the * marks the active one
open -a OrbStack      # start it, wait a few seconds
docker version        # should show a "Server:" section
```

## Python: "ModuleNotFoundError: No module named 'pystac_client'"

**When:** running `pipeline/step1_search.py` (14 Nov 2026).

**Cause:** the script ran with the `base` conda Python, not the `mangrove` environment. Each conda environment has its own Python and its own packages, and `pystac-client` is only installed in `mangrove`.

**Fix:**

```bash
conda activate mangrove
which python        # should end in /envs/mangrove/bin/python
python pipeline/step1_search.py
```

In VS Code: Cmd+Shift+P → "Python: Select Interpreter" → `mangrove`, so the Run button uses the same Python.

## Python: "TypeError: argument should be a str or an os.PathLike object ... not 'NoneType'"

**When:** `Path(os.getenv("MW_DATA_DIR"))` in `pipeline/step1_search.py` (15 Nov 2026).

**Cause:** `MW_DATA_DIR` was missing from `.env`. `os.getenv` returns `None` for a setting that doesn't exist, and `Path(None)` fails.

**Fix:** add the setting to `.env`, e.g. `MW_DATA_DIR=/Users/<you>/mangrove-data`. Every setting listed in `.env.example` must also be in `.env`.

## Slurm: "service cpu-worker refers to undefined volume mangrove_env"

**When:** `docker compose up -d` in `~/slurm-docker-cluster` after adding a shared volume for the Python environment (18 Nov 2026).

**Cause:** the volume was used inside the services (`- mangrove_env:/opt/envs`) but not declared. Docker Compose needs every named volume listed in the top-level `volumes:` section too.

**Fix:** add `mangrove_env:` to the `volumes:` list at the bottom of `docker-compose.yml`, then recreate the containers:

```bash
docker compose up -d --force-recreate slurmctld cpu-worker
```

## Slurm: "Batch job submission failed: Invalid job array specification"

**When:** `sbatch --array=2022-2024 ...` (18 Nov 2026).

**Cause:** array task numbers must be below the cluster's `MaxArraySize` (1001 here; check with `scontrol show config | grep MaxArraySize`).

**Fix:** number the tasks from 0 and turn the number into a year inside the script:

```bash
#SBATCH --array=0-2
YEAR=$((2022 + SLURM_ARRAY_TASK_ID))
```

## Slurm: "ERROR 1: PROJ: proj_create_from_database: Open of /opt/envs/mangrove/share/proj failed"

**When:** step 9 run as a Slurm job (`step9_save`), reading a GeoPackage (24 Nov 2026).

**Cause:** the jobs run the environment's Python directly (`/opt/envs/mangrove/bin/python`) without activating the environment. Activation sets `PROJ_DATA` and `GDAL_DATA`, which tell PROJ and GDAL where their data files are. Without them, GDAL can't open `proj.db` to read the GeoPackage's coordinate system. The results were still saved correctly, but the error could break steps that reproject.

**Fix:** set both in `slurm/jobs/run_step.sbatch`:

```bash
export PROJ_DATA=/opt/envs/mangrove/share/proj
export GDAL_DATA=/opt/envs/mangrove/share/gdal
```
