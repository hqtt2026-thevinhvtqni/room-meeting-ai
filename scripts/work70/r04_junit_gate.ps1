function Assert-R04NativeJUnitEvidence {
    [CmdletBinding()]
    param(
        [Parameter(Mandatory = $true)]
        [string]$JUnitPath,
        [Parameter(Mandatory = $true)]
        [string[]]$RequiredTestNames
    )

    if (-not (Test-Path -LiteralPath $JUnitPath -PathType Leaf)) {
        throw "BLOCKED: pytest returned zero but JUnit evidence is missing"
    }

    try {
        [xml]$junit = Get-Content -LiteralPath $JUnitPath -Raw
    }
    catch {
        throw "BLOCKED: JUnit evidence is not valid XML: $($_.Exception.Message)"
    }

    $allCases = @($junit.SelectNodes("//testcase"))
    if ($allCases.Count -ne $RequiredTestNames.Count) {
        throw "BLOCKED: expected exactly $($RequiredTestNames.Count) acceptance test cases; observed $($allCases.Count)"
    }
    foreach ($testName in $RequiredTestNames) {
        $caseMatches = @($allCases | Where-Object { $_.GetAttribute("name") -eq $testName })
        if ($caseMatches.Count -ne 1) {
            throw "BLOCKED: expected exactly one acceptance test case '$testName'; observed $($caseMatches.Count)"
        }

        $case = $caseMatches[0]
        if ($case.SelectSingleNode("./skipped")) {
            throw "BLOCKED: required acceptance test was skipped: $testName"
        }
        if ($case.SelectSingleNode("./failure") -or $case.SelectSingleNode("./error")) {
            throw "BLOCKED: required acceptance test did not pass: $testName"
        }
    }

    return $true
}
