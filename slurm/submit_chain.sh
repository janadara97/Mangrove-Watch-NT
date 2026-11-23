#!/bin/bash
# Submits the whole pipeline to Slurm. Each step waits for the steps it needs (afterok).
# Run: docker exec slurmctld bash /opt/mangrove-watch/slurm/submit_chain.sh

set -euo pipefail

JOB=/opt/mangrove-watch/slurm/jobs/run_step.sbatch

# 1. Downloads: no dependencies, so these 3 start together
S1=$(sbatch --parsable --job-name=step1 --array=0-2 --time=01:00:00 $JOB step1_search)
S1B=$(sbatch --parsable --job-name=step1b --array=0-2 $JOB step1b_dea)
S1C=$(sbatch --parsable --job-name=step1c --array=0 $JOB step1c_dem)

# 2. Steps 2-5: one after another (3 years side by side in each)
S2=$(sbatch --parsable --job-name=step2 --array=0-2 --dependency=afterok:$S1 $JOB step2_qa)
S3=$(sbatch --parsable --job-name=step3 --array=0-2 --dependency=afterok:$S2 $JOB step3_mask)
S4=$(sbatch --parsable --job-name=step4 --array=0-2 --mem=4G --dependency=afterok:$S3 $JOB step4_composite)
S5=$(sbatch --parsable --job-name=step5 --array=0-2 --dependency=afterok:$S4 $JOB step5_index)

# 3. Step 6 needs the index (5), DEA Mangroves (1b) and the DEM (1c)
S6=$(sbatch --parsable --job-name=step6 --array=0-2 --dependency=afterok:$S5:$S1B:$S1C $JOB step6_classify)

# 4. Steps 7-9
S7=$(sbatch --parsable --job-name=step7 --array=0-2 --dependency=afterok:$S6 $JOB step7_polygons)
S8=$(sbatch --parsable --job-name=step8 --array=1-2 --dependency=afterok:$S6 $JOB step8_change)
S9=$(sbatch --parsable --job-name=step9 --array=0-2 --dependency=afterok:$S7:$S8 $JOB step9_save)

echo "Submitted step1 $S1 ... step9 $S9"
