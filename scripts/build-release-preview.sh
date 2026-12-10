set -euo pipefail
mkdir -p /tmp/source
cd /tmp/source
tar -xf /release/candidate.tar
[[ ${SILO_CANDIDATE_TREE:-} =~ ^[0-9a-f]{40,64}$ ]]
printf 'url: "https://user9b09ef105a.github.io"\nbaseurl: "/SILO"\nsilo_tree: "%s"\n' "$SILO_CANDIDATE_TREE" > _config.production.yml
rm -rf /release/site.next
mkdir -p /release/site.next/SILO
bundle exec jekyll build --source /tmp/source --config _config.yml,_config.production.yml --strict_front_matter --destination /release/site.next/SILO
for route in brand/index.html assets/brand/silo-brand-master.png index.html library/index.html space/index.html assets/js/space-defaults.json archive/index.html public-access.json release.json LICENSE NOTICE THIRD_PARTY_NOTICES.md; do test -f "/release/site.next/SILO/$route"; done
for route in legal/index.html licensing/TRADEMARKS.html assets/brand/provenance.json; do test ! -e "/release/site.next/SILO/$route"; done
bytes=$(du -sb /release/site.next/SILO | cut -f1)
test "$bytes" -le 943718400
# Replace only the private generated preview. No author content is removed.
rm -rf /release/site.previous
if [ -d /release/site ]; then mv /release/site /release/site.previous; fi
if ! mv /release/site.next /release/site; then
  if [ -d /release/site.previous ]; then mv /release/site.previous /release/site; fi
  exit 1
fi
rm -rf /release/site.previous
