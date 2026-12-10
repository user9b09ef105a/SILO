# SILO — Docker storage recovery

## Diagnosis
The reported build log passed all PowerShell and SILO source checks. Debian package installation finished, then Docker BuildKit failed writing `/var/lib/docker/buildkit/containerd-overlayfs/metadata_v2.db` with an input/output error. This is a Docker storage failure, not an apt or SILO syntax error. The subsequent log also failed immediately writing `/var/lib/desktop-containerd/daemon/io.containerd.metadata.v1.bolt/meta.db`. This confirms that the fault is not limited to BuildKit cache. Its precise underlying cause is not established. Stop rebuilding until Docker is healthy.

## Recovery (Windows / Docker Desktop)
1. Check free disk space on the physical drive holding Docker Desktop's disk image: `Get-PSDrive -PSProvider FileSystem`, `docker system df`, and Docker Desktop Settings > Resources > Advanced (where available). Also check Windows disk/WSL health if I/O errors recur.
2. Save WSL work and quit Docker Desktop. Execute `wsl --shutdown`, then reopen Docker Desktop. Verify `docker info` and `docker compose version`.
3. Test Docker independently with `docker ps -a`, `docker volume ls`, and `docker run --rm hello-world`. If any return storage I/O errors, stop and investigate the disk or WSL virtual disk. On the Windows host, inspect `Get-PhysicalDisk`, `Get-Volume`, and run `chkdsk C: /scan` as Administrator if C: holds the Docker disk (substitute the actual drive). After recovery, retry `powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\desk.ps1` from SILO. The script builds missing images without forcing an uncached rebuild.
4. If a BuildKit I/O error persists, preserve your data before attempting repair: your repository, `.silo\desk` (including credentials and approved vault), the audience database, Desk runtime volume, and `silo-klaus-models`. Inspect named volumes with `docker volume ls`; Docker Desktop data may be in a separate virtual disk. Use a known-good backup destination. If Docker cannot read storage, seek disk/WSL recovery before destructive changes. Do not copy a live virtual disk.
5. Only when Docker is healthy enough to back up and after backups, you may consider `docker builder prune` to remove unused build cache (not named volumes); it is not guaranteed to fix corruption. This may require re-downloading build dependencies. If failures persist, use Docker Desktop Troubleshoot diagnostics and investigate the disk before repair/reinstall.

Do **not** use `docker system prune --volumes`, `docker volume prune`, `docker compose down -v`, Factory Reset or Clean/Purge Data as first-line troubleshooting. They can destroy data and downloaded models. Do not run filesystem repair against a mounted virtual disk.

## Source upgrade
After Docker recovery, stop SILO, back up repository data and runtime databases separately, and extract the v1.22.2 ZIP to a separate directory. Use `scripts\apply-source-update.ps1 -Workspace <extracted SILO directory>` from your existing repository. Preserve your custom `_config.yml` settings. Run `scripts\test-powershell.ps1` and `scripts\check.ps1` before startup.

- `scripts\desk.ps1`: reuse existing images, build missing images.
- `scripts\desk.ps1 -Rebuild`: rebuild using cache, rerun rendering regression tests.
- `scripts\desk.ps1 -CleanBuild`: explicit no-cache rebuild and regression tests; not needed to recover an I/O failure.
- `-Pull`: refresh base images; can be combined with `-CleanBuild`.
- `scripts\preview.ps1` follows the same build switch conventions.

Desk image tag is now 1.22.2 because its appearance editor changed. Preview image tag is unchanged. No database or model migration is required. No package-install retry is added because it cannot resolve a failed storage write.

## New artwork
Only `assets/brand/cooperate-banner.svg` has changed. Its central interlocking forms represent shared direction and complementary expertise. It is an editable 1600 × 520 SVG without text. In Desk > Audience > Identity & banners choose Original for COOPERATE to display it if a custom banner is currently configured. Restore Original may replace a saved custom image reference; keep a copy first. Other panel artwork and homepage are unchanged.

## Verification
The release ZIP was compared to the v1.22.0 source, SVG parsed and raster-rendered, and changed PowerShell files inspected for a single BOM and expected command branches. Actual Docker and Windows PowerShell execution are not available in the authoring environment. This source update cannot certify the health of the user's Docker virtual disk.
