$ErrorActionPreference = "Stop"
$runner = Join-Path $PSScriptRoot "run_r04_ancestor_acceptance.ps1"
$source = Get-Content -LiteralPath $runner -Raw

$forbidden = @(
    "Start-Transcript", "New-Item", "Set-Content", "Add-Content",
    "Start-Process", "Invoke-Expression", "PythonExe", "EvidenceDir",
    "RepoRoot", "pytest", "Start-Job"
)
foreach ($token in $forbidden) {
    if ($source.Contains($token)) {
        throw "Privileged runner contains prohibited operation or caller input: $token"
    }
}

$pwsh = (Get-Command pwsh -ErrorAction Stop).Source
$psi = [System.Diagnostics.ProcessStartInfo]::new()
$psi.FileName = $pwsh
$psi.Arguments = "-NoProfile -File `"$runner`""
$psi.UseShellExecute = $false
$psi.RedirectStandardOutput = $true
$psi.RedirectStandardError = $true
$process = [System.Diagnostics.Process]::Start($psi)
$stdout = $process.StandardOutput.ReadToEnd()
$stderr = $process.StandardError.ReadToEnd()
$process.WaitForExit()

if ($process.ExitCode -ne 90) {
    throw "Expected fail-closed exit 90; got $($process.ExitCode)"
}
if (($stdout + $stderr) -notmatch "BLOCKED: R-04 privileged acceptance runner is disabled") {
    throw "Expected explicit BLOCKED diagnostic was not emitted"
}
Write-Host "PASS: privileged acceptance runner performs no privileged work and exits BLOCKED"
