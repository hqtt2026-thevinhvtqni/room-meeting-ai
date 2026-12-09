[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$RepoRoot,
    [Parameter(Mandatory = $true)]
    [string]$PythonExe,
    [Parameter(Mandatory = $true)]
    [string]$EvidenceDir,
    [Parameter(Mandatory = $true)]
    [ValidatePattern('^[0-9a-fA-F]{40}$')]
    [string]$ExpectedCommit
)

$ErrorActionPreference = "Stop"
$exitCode = 90
$transcriptPath = $null
$transcriptStarted = $false
$metadataPath = $null
$metadata = [ordered]@{
    started_at = (Get-Date).ToString("o")
    completed_at = $null
    result = "NOT_STARTED"
    reason = $null
    os_caption = $null
    os_version = $null
    os_build = $null
    identity_name = $null
    identity_sid = $null
    repo_root = $null
    git_commit = $null
    git_worktree_clean = $null
    expected_commit = $ExpectedCommit.ToLowerInvariant()
    python_exe = $PythonExe
    python_version = $null
    junit_xml = $null
    transcript = $null
}

try {
    $RepoRoot = [System.IO.Path]::GetFullPath($RepoRoot)
    $PythonExe = [System.IO.Path]::GetFullPath($PythonExe)
    $EvidenceDir = [System.IO.Path]::GetFullPath($EvidenceDir)
    New-Item -ItemType Directory -Path $EvidenceDir -Force | Out-Null
    $stamp = Get-Date -Format "yyyyMMdd-HHmmss"
    $transcriptPath = Join-Path $EvidenceDir "R04-ANCESTOR-$stamp-transcript.txt"
    $metadataPath = Join-Path $EvidenceDir "R04-ANCESTOR-$stamp.json"
    $junitPath = Join-Path $EvidenceDir "R04-ANCESTOR-$stamp-junit.xml"
    $metadata.transcript = $transcriptPath
    $metadata.junit_xml = $junitPath
    Start-Transcript -Path $transcriptPath -Force | Out-Null
    $transcriptStarted = $true

    Write-Host "===== R-04 NATIVE ANCESTOR ACCEPTANCE ====="
    Write-Host "Timestamp: $($metadata.started_at)"

    $os = Get-CimInstance Win32_OperatingSystem
    $identity = [System.Security.Principal.WindowsIdentity]::GetCurrent()
    $metadata.os_caption = $os.Caption
    $metadata.os_version = $os.Version
    $metadata.os_build = [string]$os.BuildNumber
    $metadata.identity_name = $identity.Name
    $metadata.identity_sid = $identity.User.Value
    $metadata.repo_root = $RepoRoot

    Write-Host "OS: $($os.Caption)"
    Write-Host "Version: $($os.Version)"
    Write-Host "Build: $($os.BuildNumber)"
    Write-Host "Identity: $($identity.Name)"
    Write-Host "SID: $($identity.User.Value)"

    if ($os.BuildNumber -ne "19045") {
        throw "REJECTED: expected Windows 10 build 19045; observed $($os.BuildNumber)"
    }
    if ($identity.User.Value -ne "S-1-5-18") {
        throw "REJECTED: process must already be running as NT AUTHORITY\SYSTEM (S-1-5-18). No elevation or identity change is attempted."
    }

    if (-not (Test-Path -LiteralPath $RepoRoot -PathType Container)) {
        throw "REJECTED: RepoRoot does not exist"
    }
    if (-not (Test-Path -LiteralPath $PythonExe -PathType Leaf)) {
        throw "REJECTED: Python executable does not exist"
    }

    $gitRoot = (& git -C $RepoRoot rev-parse --show-toplevel 2>&1)
    if ($LASTEXITCODE -ne 0) {
        throw "REJECTED: RepoRoot is not a readable Git worktree: $gitRoot"
    }
    $gitRoot = [System.IO.Path]::GetFullPath(($gitRoot | Select-Object -Last 1).Trim())
    if ($gitRoot.TrimEnd('\') -ne $RepoRoot.TrimEnd('\')) {
        throw "REJECTED: Git root does not match supplied RepoRoot"
    }

    $head = (& git -C $RepoRoot rev-parse HEAD 2>&1)
    if ($LASTEXITCODE -ne 0) {
        throw "REJECTED: unable to read Git HEAD"
    }
    $head = ($head | Select-Object -Last 1).Trim().ToLowerInvariant()
    $metadata.git_commit = $head
    if ($head -ne $ExpectedCommit.ToLowerInvariant()) {
        throw "REJECTED: commit mismatch; expected $ExpectedCommit, observed $head"
    }

    $dirty = @(& git -C $RepoRoot status --porcelain 2>&1)
    if ($LASTEXITCODE -ne 0) {
        throw "REJECTED: unable to inspect Git worktree state"
    }
    $metadata.git_worktree_clean = ($dirty.Count -eq 0)
    if ($dirty.Count -ne 0) {
        Write-Host "Dirty worktree entries:"
        $dirty | ForEach-Object { Write-Host $_ }
        throw "REJECTED: worktree must be clean so acceptance source provenance is unambiguous"
    }

    $testFile = Join-Path $RepoRoot "tests\test_w14_r04_windows_ancestor_acceptance.py"
    $walkerFile = Join-Path $RepoRoot "execution_host\windows_ancestor_walker.py"
    if (-not (Test-Path -LiteralPath $testFile -PathType Leaf) -or -not (Test-Path -LiteralPath $walkerFile -PathType Leaf)) {
        throw "REJECTED: required R-04 acceptance source files are missing"
    }

    $pythonVersion = (& $PythonExe --version 2>&1)
    if ($LASTEXITCODE -ne 0) {
        throw "REJECTED: Python executable did not start"
    }
    $metadata.python_version = ($pythonVersion | Select-Object -Last 1).Trim()
    Write-Host "Python: $($metadata.python_version)"
    Write-Host "Git commit: $head"
    Write-Host "Worktree clean: $($metadata.git_worktree_clean)"

    Push-Location $RepoRoot
    try {
        & $PythonExe -m pytest -vv -s -rA "tests/test_w14_r04_windows_ancestor_acceptance.py" "--junitxml=$junitPath"
        $exitCode = $LASTEXITCODE
    }
    finally {
        Pop-Location
    }

    if ($exitCode -eq 0) {
        $metadata.result = "PASS"
        $metadata.reason = "pytest_exit_code_0"
    }
    else {
        $metadata.result = "FAIL"
        $metadata.reason = "pytest_exit_code_$exitCode"
    }
}
catch {
    $metadata.result = "BLOCKED"
    $metadata.reason = $_.Exception.Message
    Write-Error $_
}
finally {
    $metadata.completed_at = (Get-Date).ToString("o")
    if ($metadataPath) {
        $metadata | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $metadataPath -Encoding UTF8
        Write-Host "Metadata: $metadataPath"
    }
    if ($transcriptStarted) {
        Stop-Transcript | Out-Null
        Write-Host "Transcript: $transcriptPath"
    }
}

exit $exitCode
