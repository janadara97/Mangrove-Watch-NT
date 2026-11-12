# Mangrove Watch NT

Maps mangrove extent and change in Darwin Harbour from Sentinel-2 imagery.
Processing runs as Slurm jobs on a small Docker HPC cluster. Results go to a web map and Power BI.

Contains modified Copernicus Sentinel data.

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

Problems and fixes: [docs/troubleshooting.md](docs/troubleshooting.md)
