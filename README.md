# Mangrove Watch NT

Maps mangrove extent and change in Darwin Harbour from Sentinel-2 imagery.
Processing runs as Slurm jobs on a small Docker HPC cluster. Results go to a web map and Power BI.

Contains modified Copernicus Sentinel data.
Reference map: DEA Mangroves © Geoscience Australia, CC BY 4.0.
Elevation: SRTM 1 Second DEM-S © Geoscience Australia, CC BY 4.0.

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
python pipeline/step1c_dem.py             # download the elevation model (once)
python pipeline/step2_qa.py 2024          # pass/fail each day -> ops.qa_result
python pipeline/step3_mask.py 2024        # hide cloud and shadow pixels
python pipeline/step4_composite.py 2024   # median of the clear days
python pipeline/step5_index.py 2024       # NDVI and MVI
python pipeline/step6_classify.py 2024    # mangrove: NDVI > 0.3, MVI > 1.5, height <= 8 m
python pipeline/step7_polygons.py 2024    # mangrove patches as polygons, in hectares
python pipeline/step8_change.py 2024      # gain and loss since the year before
python pipeline/step9_save.py 2024        # files to products/, results to PostGIS
```

Run once to choose the MVI threshold: `python pipeline/step6_tune.py`.
Random forest comparison: `python pipeline/step6_rf.py 2024`.

Database tables: run each file in `db/postgis/` in order, for example
`docker exec -i mangrove-watch-nt-postgis-1 psql -U pipeline -d mangrove < db/postgis/004_results.sql`.

## Results so far (East Arm)

Mangrove area from the polygons (patches under 0.1 ha dropped). Checked against
DEA Mangroves on test squares that were not used to choose the threshold.

| Year | Mangrove area | DEA Mangroves | Found | Right |
|------|---------------|---------------|-------|-------|
| 2022 | 5,734 ha | 5,939 ha | 92% | 95% |
| 2023 | 5,712 ha | 5,948 ha | 92% | 96% |
| 2024 | 5,721 ha | 5,951 ha | 92% | 95% |

| Change | Gain | Loss | Net |
|--------|------|------|-----|
| 2022 → 2023 | 18.4 ha | 34.1 ha | −15.6 ha |
| 2023 → 2024 | 33.6 ha | 14.5 ha | +19.1 ha |

Mangrove extent is stable: year-to-year change is under 0.5%, mostly on the
landward edge, which is more likely seasonal conditions than real gain or loss.

Elevation mask: pixels higher than 8 m (SRTM 1 Second DEM-S, Geoscience Australia)
can't be mangrove. A 5 m limit was tested but removed about 430 ha of real mangroves,
because the 30 m DEM still holds some tree height and a few metres of error.
Copernicus DEM was not used: it measures the top of the trees.

Random forest comparison: F1 0.95 against 0.93 for the threshold. The threshold
is kept as the main method because it uses one fixed rule for every year.

Problems and fixes: [docs/troubleshooting.md](docs/troubleshooting.md)
