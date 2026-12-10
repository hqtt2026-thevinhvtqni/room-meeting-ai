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
    identity_source = $null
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

    if (-not ("R04ProcessTokenProbe" -as [type])) {
    Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public static class R04ProcessTokenProbe {
    [DllImport("kernel32.dll")]
    private static extern IntPtr GetCurrentProcess();
    [DllImport("kernel32.dll", SetLastError = true)]
    private static extern bool CloseHandle(IntPtr handle);
    [DllImport("kernel32.dll", SetLastError = true)]
    private static extern IntPtr LocalFree(IntPtr memory);
    [DllImport("advapi32.dll", SetLastError = true)]
    private static extern bool OpenProcessToken(IntPtr process, UInt32 access, out IntPtr token);
    [DllImport("advapi32.dll", SetLastError = true)]
    private static extern bool GetTokenInformation(IntPtr token, int infoClass, IntPtr info, UInt32 length, out UInt32 needed);
    [DllImport("advapi32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    private static extern bool ConvertSidToStringSid(IntPtr sid, out IntPtr stringSid);
    public static string GetPrimaryUserSid() {
        IntPtr token = IntPtr.Zero, buffer = IntPtr.Zero, stringSid = IntPtr.Zero;
        try {
            if (!OpenProcessToken(GetCurrentProcess(), 0x0008, out token))
                throw new System.ComponentModel.Win32Exception(Marshal.GetLastWin32Error(), "OpenProcessToken failed");
            UInt32 needed;
            GetTokenInformation(token, 1, IntPtr.Zero, 0, out needed);
            if (needed == 0)
                throw new System.ComponentModel.Win32Exception(Marshal.GetLastWin32Error(), "GetTokenInformation size failed");
            buffer = Marshal.AllocHGlobal((int)needed);
            if (!GetTokenInformation(token, 1, buffer, needed, out needed))
                throw new System.ComponentModel.Win32Exception(Marshal.GetLastWin32Error(), "GetTokenInformation failed");
            IntPtr sid = Marshal.ReadIntPtr(buffer);
            if (!ConvertSidToStringSid(sid, out stringSid))
                throw new System.ComponentModel.Win32Exception(Marshal.GetLastWin32Error(), "ConvertSidToStringSid failed");
            return Marshal.PtrToStringUni(stringSid);
        } finally {
            if (stringSid != IntPtr.Zero) LocalFree(stringSid);
            if (buffer != IntPtr.Zero) Marshal.FreeHGlobal(buffer);
            if (token != IntPtr.Zero) CloseHandle(token);
        }
    }
}
"@ -ErrorAction Stop
    }

    $os = Get-CimInstance Win32_OperatingSystem
    $threadIdentity = [System.Security.Principal.WindowsIdentity]::GetCurrent()
    $processSid = [R04ProcessTokenProbe]::GetPrimaryUserSid()
    $metadata.os_caption = $os.Caption
    $metadata.os_version = $os.Version
    $metadata.os_build = [string]$os.BuildNumber
    $metadata.identity_name = "Process primary token"
    $metadata.identity_sid = $processSid
    $metadata.identity_source = "OpenProcessToken(GetCurrentProcess())"
    $metadata.repo_root = $RepoRoot

    Write-Host "OS: $($os.Caption)"
    Write-Host "Version: $($os.Version)"
    Write-Host "Build: $($os.BuildNumber)"
    Write-Host "Thread identity (diagnostic only): $($threadIdentity.Name)"
    Write-Host "Process primary token SID: $processSid"

    if ($os.BuildNumber -ne "19045") {
        throw "REJECTED: expected Windows 10 build 19045; observed $($os.BuildNumber)"
    }
    if ($processSid -ne "S-1-5-18") {
        throw "REJECTED: process primary token must be NT AUTHORITY\\SYSTEM (S-1-5-18). No elevation or identity change is attempted."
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
        if (-not (Test-Path -LiteralPath $junitPath -PathType Leaf)) {
            throw "BLOCKED: pytest returned zero but JUnit evidence is missing"
        }
        [xml]$junit = Get-Content -LiteralPath $junitPath -Raw
        $requiredNativeTests = @(
            "test_local_system_native_walk_and_ancestor_rename_pin",
            "test_local_system_native_walk_pins_each_named_ancestor_component",
            "test_local_system_native_walk_rejects_reparse_ancestor",
            "test_local_system_native_walk_rejects_reparse_at_each_broker_depth",
            "test_local_system_native_walk_resists_concurrent_ancestor_substitution"
        )
        $allCases = @($junit.SelectNodes("//testcase"))
        foreach ($testName in $requiredNativeTests) {
            $matches = @($allCases | Where-Object { $_.GetAttribute("name") -eq $testName })
            if ($matches.Count -ne 1) {
                throw "BLOCKED: expected exactly one native test case '$testName'; observed $($matches.Count)"
            }
            $case = $matches[0]
            if ($case.SelectSingleNode("./skipped")) {
                throw "BLOCKED: required native test was skipped: $testName"
            }
            if ($case.SelectSingleNode("./failure") -or $case.SelectSingleNode("./error")) {
                throw "BLOCKED: required native test did not pass: $testName"
            }
        }
        $metadata.result = "PASS"
        $metadata.reason = "all_required_native_tests_executed_without_skip_or_failure"
    }
    else {
        $metadata.result = "FAIL"
        $metadata.reason = "pytest_exit_code_$exitCode"
    }
}
catch {
    $exitCode = 90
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
