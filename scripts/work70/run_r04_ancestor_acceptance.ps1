[CmdletBinding()]
param()

# Deliberately inert until an authenticated machine policy, trusted runtime,
# pinned evidence root and verified token-provenance boundary are implemented.
# This script performs no filesystem writes and launches no child process.
[Console]::Error.WriteLine(
    "BLOCKED: R-04 privileged acceptance runner is disabled pending authenticated machine trust policy and token provenance."
)
exit 90
