# Publishing

Use Desk Create to save and preview a workspace. Prepare a local post, then open Execute. Review all added, changed and deleted Git-visible files. Build release preview and preflight, inspect port 4001, then confirm `EXECUTE RELEASE`. Do not continue if the candidate changed or checks fail. Private drafts are not published. Settings and public identity changes follow the same flow. The release revision receipt is `/SILO/release.json` on Pages; it records the deployed commit. The live site can remain available while all local services are stopped.

For advanced recovery, use the individual PR operations in Execute or the host publishing scripts after reviewing their parameters. Never force-push or bypass required checks. Keep secrets and private notes out of the public tree.
