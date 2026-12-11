# ClinicalTrials.gov API v2

Public GET requests use `https://clinicaltrials.gov/api/v2` without an API key. Run `scripts/fetch_trials.sh` or `scripts/fetch_trials.ps1`. The Python equivalent lives in `src/data/ctgov_client.py`.

    curl "https://clinicaltrials.gov/api/v2/version"

    curl -G "https://clinicaltrials.gov/api/v2/studies" \
      --data-urlencode "query.cond=breast cancer" \
      --data-urlencode "filter.overallStatus=RECRUITING" \
      --data-urlencode "fields=NCTId,BriefTitle,OverallStatus,Condition,Phase,EligibilityCriteria,MinimumAge,MaximumAge,Sex,HealthyVolunteers" \
      --data-urlencode "pageSize=20" --data-urlencode "countTotal=true"

    curl "https://clinicaltrials.gov/api/v2/studies/{NCT_ID}?fields=NCTId,BriefTitle,EligibilityCriteria,MinimumAge,MaximumAge,Sex"

Use `nextPageToken` as the next request's `pageToken`. The maximum page size is 1,000. Set parameters in the query string. GET request bodies are unsupported and can trigger HTTP/2 errors. Restrict fields before every request to avoid collecting investigator contacts. Snapshot capture stores eligibility data and version metadata under `data/snapshots/<date>/`. A historical comparison should use two captured versions or a labelled simulation. The public Record History interface and the current-data API serve different purposes.

[Official API reference](https://clinicaltrials.gov/data-api/api) · [Record history guide](https://clinicaltrials.gov/study-basics/how-to-read-study-record)
