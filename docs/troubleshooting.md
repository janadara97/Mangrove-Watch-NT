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
