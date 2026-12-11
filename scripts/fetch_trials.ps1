param([string]$Condition = 'breast cancer', [ValidatePattern('^NCT[0-9]{8}$')][string]$NctId)
$registry = 'https://clinicaltrials.gov/api/v2'
curl.exe --fail --silent --show-error "$registry/version"
if ($LASTEXITCODE) { exit $LASTEXITCODE }
curl.exe --fail --silent --show-error -G "$registry/studies" `
    --data-urlencode "query.cond=$Condition" `
    --data-urlencode 'filter.overallStatus=RECRUITING' `
    --data-urlencode 'fields=NCTId,BriefTitle,OverallStatus,Condition,Phase,EligibilityCriteria,MinimumAge,MaximumAge,Sex,HealthyVolunteers' `
    --data-urlencode 'pageSize=20' --data-urlencode 'countTotal=true'
if ($LASTEXITCODE) { exit $LASTEXITCODE }
if ($NctId) {
    curl.exe --fail --silent --show-error "$registry/studies/${NctId}?fields=NCTId,BriefTitle,EligibilityCriteria,MinimumAge,MaximumAge,Sex"
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
}
