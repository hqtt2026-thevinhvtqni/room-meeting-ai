$ErrorActionPreference = "Stop"
. (Join-Path $PSScriptRoot "r04_junit_gate.ps1")

$runnerPath = Join-Path $PSScriptRoot "run_r04_ancestor_acceptance.ps1"
if (-not (Test-Path -LiteralPath $runnerPath -PathType Leaf)) {
    throw "TEST FAILURE: native acceptance runner is missing"
}
$runnerSource = Get-Content -LiteralPath $runnerPath -Raw
if ($runnerSource -notmatch '\$junitGateFile\s*=\s*Join-Path\s+\$RepoRoot\s+"scripts\\work70\\r04_junit_gate\.ps1"') {
    throw "TEST FAILURE: native runner does not bind the JUnit validator path"
}
if ($runnerSource -notmatch 'Test-Path\s+-LiteralPath\s+\$junitGateFile\s+-PathType\s+Leaf') {
    throw "TEST FAILURE: native runner does not fail closed when the JUnit validator is missing"
}
if ($runnerSource -notmatch '\.\s+\$junitGateFile') {
    throw "TEST FAILURE: native runner does not dot-source the guarded JUnit validator"
}
Write-Host "PASS: native runner binds, checks, and loads the JUnit validator"

$required = @(
    "test_local_system_guard_does_not_hide_identity_api_failure",
    "test_local_system_guard_skips_only_confirmed_non_system",
    "test_local_system_native_walk_and_ancestor_rename_pin",
    "test_local_system_native_walk_pins_each_named_ancestor_component",
    "test_local_system_native_walk_rejects_reparse_ancestor",
    "test_local_system_native_walk_rejects_reparse_at_each_broker_depth",
    "test_local_system_native_walk_resists_concurrent_ancestor_substitution"
)

$tempRoot = Join-Path ([System.IO.Path]::GetTempPath()) ("r04-junit-gate-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $tempRoot | Out-Null

function Write-JUnitFixture {
    param([string]$Name, [string]$Xml)
    $path = Join-Path $tempRoot $Name
    [System.IO.File]::WriteAllText($path, $Xml, [System.Text.UTF8Encoding]::new($false))
    return $path
}

function Assert-GateBlocks {
    param([string]$Name, [string]$Xml, [string]$ExpectedMessage)
    $path = Write-JUnitFixture -Name $Name -Xml $Xml
    try {
        $null = Assert-R04NativeJUnitEvidence -JUnitPath $path -RequiredTestNames $required
        throw "TEST FAILURE: gate unexpectedly accepted fixture '$Name'"
    }
    catch {
        if ($_.Exception.Message -notlike "*$ExpectedMessage*") {
            throw "TEST FAILURE: fixture '$Name' blocked for unexpected reason: $($_.Exception.Message)"
        }
    }
}

try {
    $passingCases = @($required | ForEach-Object { '<testcase classname="native" name="' + $_ + '" />' }) -join ""
    $validPath = Write-JUnitFixture -Name "all-pass.xml" -Xml ('<testsuite tests="7">' + $passingCases + '</testsuite>')
    if (-not (Assert-R04NativeJUnitEvidence -JUnitPath $validPath -RequiredTestNames $required)) {
        throw "TEST FAILURE: valid all-pass fixture was not accepted"
    }
    Write-Host "PASS: all seven required acceptance cases accepted"

    $missingCases = @($required | Select-Object -Skip 1 | ForEach-Object { '<testcase classname="native" name="' + $_ + '" />' }) -join ""
    Assert-GateBlocks -Name "missing.xml" -Xml ('<testsuite tests="6">' + $missingCases + '</testsuite>') -ExpectedMessage "expected exactly 7 acceptance test cases"
    Write-Host "PASS: missing required case blocked"

    $duplicateCases = @($required | Select-Object -SkipLast 1 | ForEach-Object { '<testcase classname="native" name="' + $_ + '" />' }) -join ""
    $duplicateCases += '<testcase classname="native" name="' + $required[0] + '" />'
    Assert-GateBlocks -Name "duplicate.xml" -Xml ('<testsuite tests="8">' + $duplicateCases + '</testsuite>') -ExpectedMessage "expected exactly one acceptance test case"
    Write-Host "PASS: duplicate required case blocked"

    $unexpectedCases = $passingCases + '<testcase classname="native" name="unexpected_extra_case" />'
    Assert-GateBlocks -Name "unexpected-extra.xml" -Xml ('<testsuite tests="8">' + $unexpectedCases + '</testsuite>') -ExpectedMessage "expected exactly 7 acceptance test cases"
    Write-Host "PASS: unexpected extra case blocked"

    $skippedCases = @($required | ForEach-Object {
        if ($_ -eq $required[0]) { '<testcase classname="native" name="' + $_ + '"><skipped /></testcase>' }
        else { '<testcase classname="native" name="' + $_ + '" />' }
    }) -join ""
    Assert-GateBlocks -Name "skipped.xml" -Xml ('<testsuite tests="7" skipped="1">' + $skippedCases + '</testsuite>') -ExpectedMessage "required acceptance test was skipped"
    Write-Host "PASS: skipped required case blocked"

    $failureCases = @($required | ForEach-Object {
        if ($_ -eq $required[0]) { '<testcase classname="native" name="' + $_ + '"><failure message="expected failure" /></testcase>' }
        else { '<testcase classname="native" name="' + $_ + '" />' }
    }) -join ""
    Assert-GateBlocks -Name "failure.xml" -Xml ('<testsuite tests="7" failures="1">' + $failureCases + '</testsuite>') -ExpectedMessage "required acceptance test did not pass"
    Write-Host "PASS: failed required case blocked"

    $errorCases = @($required | ForEach-Object {
        if ($_ -eq $required[0]) { '<testcase classname="native" name="' + $_ + '"><error message="expected error" /></testcase>' }
        else { '<testcase classname="native" name="' + $_ + '" />' }
    }) -join ""
    Assert-GateBlocks -Name "error.xml" -Xml ('<testsuite tests="7" errors="1">' + $errorCases + '</testsuite>') -ExpectedMessage "required acceptance test did not pass"
    Write-Host "PASS: errored required case blocked"

    $malformedPath = Write-JUnitFixture -Name "malformed.xml" -Xml "<testsuite><testcase>"
    try {
        $null = Assert-R04NativeJUnitEvidence -JUnitPath $malformedPath -RequiredTestNames $required
        throw "TEST FAILURE: malformed XML was accepted"
    }
    catch {
        if ($_.Exception.Message -notlike "*not valid XML*") { throw }
    }
    Write-Host "PASS: malformed XML blocked"

    $missingPath = Join-Path $tempRoot "does-not-exist.xml"
    try {
        $null = Assert-R04NativeJUnitEvidence -JUnitPath $missingPath -RequiredTestNames $required
        throw "TEST FAILURE: missing JUnit file was accepted"
    }
    catch {
        if ($_.Exception.Message -notlike "*evidence is missing*") { throw }
    }
    Write-Host "PASS: missing JUnit file blocked"
}
finally {
    Remove-Item -LiteralPath $tempRoot -Recurse -Force -ErrorAction SilentlyContinue
}
