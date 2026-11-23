#!/bin/bash
#SBATCH --partition=cpu
#SBATCH --cpus-per-task=1
#SBATCH --mem=2G
#SBATCH --time=00:30:00
#SBATCH --output=/data/logs/%x_%A_%a.out

# Runs one pipeline step for one year.
# Usage: sbatch --job-name=step5 --array=0-2 run_step.sbatch step5_index

set -euo pipefail

export MW_DATA_DIR=/data
export PG_HOST=host.docker.internal
export PROJ_DATA=/opt/envs/mangrove/share/proj   # coordinate system data (conda activate sets this)
export GDAL_DATA=/opt/envs/mangrove/share/gdal

STEP=$1
YEAR=$((2022 + SLURM_ARRAY_TASK_ID))

echo "$STEP for $YEAR on $(hostname)"
/opt/envs/mangrove/bin/python /opt/mangrove-watch/pipeline/$STEP.py "$YEAR"
