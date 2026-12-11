#!/usr/bin/env bash
set -euo pipefail
base=https://clinicaltrials.gov/api/v2
curl --fail --show-error --silent "$base/version"
printf '\n'
curl --fail --show-error --silent -G "$base/studies" \
  --data-urlencode "query.cond=${1:-breast cancer}" \
  --data-urlencode "filter.overallStatus=RECRUITING" \
  --data-urlencode "fields=NCTId,BriefTitle,OverallStatus,Condition,Phase,EligibilityCriteria,MinimumAge,MaximumAge,Sex,HealthyVolunteers" \
  --data-urlencode "pageSize=20" --data-urlencode "countTotal=true"
printf '\n'
if [[ -n "${2:-}" ]]; then
  [[ "$2" =~ ^NCT[0-9]{8}$ ]]
  curl --fail --show-error --silent "$base/studies/$2?fields=NCTId,BriefTitle,EligibilityCriteria,MinimumAge,MaximumAge,Sex"
  printf '\n'
fi
