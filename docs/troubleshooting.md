# Troubleshooting

Every real problem hit while building this, with the cause and the fix.

## Docker: "Cannot connect to the Docker daemon at unix:///.../.orbstack/run/docker.sock"

**When:** any `docker` command on the Mac (12 Nov 2026).

**Cause:** both OrbStack and Docker Desktop are installed. The Docker CLI was set to talk to OrbStack (the active "context"), and OrbStack wasn't running. The project uses Docker Desktop.

**Fix:**

```bash
docker context ls                  # the * marks the active one
docker context use desktop-linux   # switch to Docker Desktop
open -a Docker                     # start Docker Desktop, wait for it
docker version                     # should show a "Server:" section
```
