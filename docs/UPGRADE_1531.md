# SILO 1.53.1 — FDEI and consolidated operations

- Default homepage statement: FDEI / Fetch · Decode · Execute · Impact / دریافت · رمزگشایی · اجرا · اثرگذاری. GYHN closing retained; optional notes are empty by default. Existing Desk fields remain editable. If restoring an old profile backup, reset those fields to the new defaults or the older copy may reappear.
- Heritage Forest, Ocean, Mist, VERDANT garden, prayer-time calendar, original artwork and other application features retained.
- Main SILO repo is the sole public-source repository. Develop on local feature branches or an external worktree. The optional staging compose file is a local-only preview facility, not a separate repo requirement. Stop production Desk before switching its checkout away from main. Do not put secret development material in a public repo or push private branches.
- Private evidence belongs in sibling SILO-records. Do not nest or publish it. Backups and Git records serve different purposes.
- Windows installation must pass Control.ps1 -Action Test and the remote Quality Gate before production use. See workspace START_HERE.md / PLAYBOOK.md (outside this public repo).

- A new stable `silo-desk-runtime-v2` named volume starts the fresh Desk installation without mounting legacy runtime sessions. The old volume is not deleted. Back it up before any intentional cleanup.
