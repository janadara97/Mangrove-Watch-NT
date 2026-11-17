# Mangrove Watch NT

Maps mangrove extent and change in Darwin Harbour from Sentinel-2 imagery.
Processing runs as Slurm jobs on a small Docker HPC cluster. Results go to a web map and Power BI.

Contains modified Copernicus Sentinel data.
Reference map: DEA Mangroves © Geoscience Australia, CC BY 4.0.

## Quick start (Mac)

```bash
# 1. Python environment (Miniconda)
conda env create -f environment.yml
conda activate mangrove

# 2. Data folders (outside the repo)
mkdir -p ~/mangrove-data/{raw,interim,products,field/photos,logs}

# 3. Settings
cp .env.example .env        # set MW_DATA_DIR to the full path of ~/mangrove-data
```

## Run the pipeline (one year)

```bash
python pipeline/step1_search.py 2024      # download dry-season Sentinel-2 days
python pipeline/step1b_dea.py 2024        # download DEA Mangroves (reference map)
python pipeline/step2_qa.py 2024          # pass/fail each day -> ops.qa_result
python pipeline/step3_mask.py 2024        # hide cloud and shadow pixels
python pipeline/step4_composite.py 2024   # median of the clear days
python pipeline/step5_index.py 2024       # NDVI and MVI
python pipeline/step6_classify.py 2024    # mangrove map: NDVI > 0.3 and MVI > 1.75
```

Run once to choose the MVI threshold: `python pipeline/step6_tune.py`.
Random forest comparison: `python pipeline/step6_rf.py 2024`.

## Results so far (East Arm)

Checked against DEA Mangroves on test squares that were not used to choose the threshold.

| Year | Mangrove area | DEA Mangroves | Found | Right |
|------|---------------|---------------|-------|-------|
| 2022 | 5,658 ha | 5,939 ha | 91% | 95% |
| 2023 | 5,600 ha | 5,948 ha | 91% | 96% |
| 2024 | 5,653 ha | 5,951 ha | 90% | 95% |

Random forest comparison: F1 0.95 against 0.92–0.93 for the threshold. The threshold
is kept as the main method because it uses one fixed rule for every year.

Problems and fixes: [docs/troubleshooting.md](docs/troubleshooting.md)
