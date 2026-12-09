# WP-CO-05 R-04 — Windows Workspace Broker Implementation Contract

Status: IMPLEMENTATION CONTRACT — BROKER NOT IMPLEMENTED
Date: 2026-12-09
Parent candidate: PR #99 head 735babf60e4588db8321e7a0590ae9d68131ab84
Branch: work/wp-co05-r04-windows-broker-20261209

## 1. Scope and non-goals

This contract defines the privileged Windows boundary required to turn the existing digest-bound, unsealed staging copy into an execution lease. It does not claim that ACL enforcement, restricted-token execution, attestation, or lease integration exists.

No Windows service is installed or started by this work. No local account, privilege, ACL, service configuration, or running process is changed. The existing W14 HTTP 503 hard gate remains mandatory.

## 2. Trust boundaries

- Core remains the authority for Work Grant, policy revision, execution ID, and expected source SHA-256.
- W14 is an unprivileged orchestrator. It may request a lease and verify a broker receipt, but must not be able to assert that Windows enforcement occurred.
- The broker is a separately provisioned Windows service boundary. It alone creates and seals snapshots, creates restricted execution tokens, owns Job Objects, and decides when a lease can be released.
- W10 is an execution client. It receives only a broker-authorized execution envelope and must not receive Core credentials or broker signing authority.
- The worker and every descendant are untrusted. They must not be able to modify snapshot content, snapshot namespace, broker evidence, lease state, or authoritative W14 receipts.

The broker service identity, worker identity provisioning, service privileges, signing-key storage, and upgrade/recovery policy must be explicitly provisioned and verified. If any of these prerequisites cannot be established, acquisition returns BLOCKED before process creation.

## 3. Required IPC contract

Use a local named pipe with an explicit security descriptor. Do not use an unauthenticated localhost TCP listener.

The broker must:
1. Create the pipe with a DACL granting connect rights only to the configured W14 service identity and administrators/SYSTEM required for operations.
2. Authenticate the connecting client using the OS token and verify the client SID and process identity against configured W14 policy. Do not trust a SID, PID, or executable path supplied in the message.
3. Obtain the client PID from the pipe using GetNamedPipeClientProcessId and inspect the process token. Reject unexpected identity, session, integrity, or executable identity.
4. Apply message framing, strict size limits, schema validation, nonce/replay protection, and bounded request timeouts.
5. Bind every request to Core Grant ID, Work ID, execution ID, policy revision, source digest, and a unique request nonce.
6. Return only opaque lease/snapshot identifiers and a signed attestation. Never transfer a privileged broker handle or signing key to W14 or W10.
7. Treat disconnect after lease creation as an uncertain state. Recover by lease ID; never silently create a second lease or launch a second worker.

## 4. Snapshot and namespace enforcement

The broker must create snapshots under a broker-owned root whose parent namespace is not writable by W14, W10, or the worker.

The protected DACL must be explicit and protected from inheritance. At minimum:
- SYSTEM and the broker service SID receive only the administrative rights required by the implementation.
- The execution identity receives read/list/traverse/execute rights only.
- W14 receives no write/delete/WRITE_DAC/WRITE_OWNER rights over the sealed snapshot.
- Worker receives no write/delete/WRITE_DAC/WRITE_OWNER rights over the snapshot or its parent.
- No untrusted principal may create entries, rename, delete, replace, create hard links, or introduce reparse points in the snapshot namespace.

The broker must verify owner, DACL, inheritance protection, effective access, and file/directory identity after applying the ACL. It must reject unexpected ACEs, inherited grants, deny/allow ordering ambiguities, and unsupported filesystem/security configurations. Do not infer security from icacls text output alone.

Materialization must use handle-relative/no-follow operations where available, reject reparse points and hard links, verify file identity before and after copy, and re-hash the staged tree. The current Python os.walk/path-based materializer is only staging code and is not promoted to a security boundary.

## 5. Worker token and launch

A dedicated non-interactive execution identity must be provisioned separately from the broker identity. The worker token must be created or obtained by the broker and verified before launch.

The broker must verify:
- User SID and enabled/deny-only groups.
- Restricted SIDs and disabled privileges.
- Integrity level and session.
- No enabled privilege permitting ACL/owner changes, debugging, token duplication/escalation, or service control.
- No writable access to broker roots, snapshot parent, evidence authority, or W14 state.
- Writable TEMP/TMP/HOME/cache/output paths are all inside the separate output root.

The broker creates the worker suspended, assigns it to a Job Object configured with KILL_ON_JOB_CLOSE and the required descendant/process limits, verifies assignment and job configuration, then resumes the primary thread. Any failure before resume terminates the suspended process and returns BLOCKED.

Do not accept a W10 text response as proof that a process exited. The broker must observe Job Object active-process-zero using kernel job accounting/completion notifications, and retain the lease until that condition is observed.

## 6. Attestation

A receipt ID or opaque random string is not an attestation.

The broker must sign a canonical, versioned payload containing:
- issuer/key ID and protocol version;
- Core Grant ID, Work ID, execution ID, policy revision, request nonce;
- snapshot ID and SHA-256;
- output root ID (not a caller-selected arbitrary path);
- execution user SID and token profile digest;
- ACL/enforcement profile version and DACL digest;
- Job Object ID/configuration and lease ID;
- creation time, expiry/lease state, and broker sequence number.

Use an asymmetric signature with the private key held by the broker in a protected Windows key store (CNG/TPM-backed where available). W14 receives only the public verification key and must verify signature, issuer/key ID, canonical encoding, grant binding, nonce, expiry, and policy profile. Key rotation and revocation must be explicit. If secure key storage or independent public-key pinning is unavailable, fail closed. HMAC with a shared W14 secret is not accepted because it lets W14 mint broker-looking attestations.

## 7. Lease and crash recovery

State machine:

REQUEST_VALIDATED
-> SOURCE_MATERIALIZED
-> SNAPSHOT_VERIFIED
-> ACL_SEALED
-> TOKEN_VERIFIED
-> JOB_CREATED
-> WORKER_CREATED_SUSPENDED
-> WORKER_ASSIGNED
-> ATTESTED
-> WORKER_RESUMED
-> JOB_ACTIVE
-> JOB_EMPTY
-> FINAL_SNAPSHOT_VERIFIED
-> LEASE_RELEASED

Before WORKER_RESUMED, any failure is BLOCKED and the suspended process is terminated. After WORKER_RESUMED, uncertainty is IN_DOUBT; do not auto-dispatch or release the lease until broker recovery proves Job Object empty. A broker crash must not orphan a live worker: the service/job handle ownership and service shutdown behavior must be tested. Recovery must reconcile persisted lease records with live kernel job state; missing or ambiguous state remains IN_DOUBT.

## 8. Required acceptance evidence

On Windows 10 Pro build 19045 and supported Windows CI:
- Effective-access probes for W14, broker, worker, SYSTEM, and Administrators.
- Worker write/create/delete/rename/replace/ACL/owner/hard-link/reparse attempts all denied on snapshot and parent.
- Worker can write only to output/cache/temp roots.
- Broker and W14 cannot forge each other's authority; invalid signatures, wrong grant/digest/nonce/key, expired receipt, and replay are rejected.
- Suspended launch ordering is observed: no worker instruction executes before Job assignment and attestation.
- Parent, child, grandchild, and escaped-process attempts remain contained; Job active process count reaches zero before lease release.
- Broker stop/crash/restart at every state transition; no premature lease release or duplicate dispatch.
- Mutation races against source, snapshot, and parent namespace.
- Record Windows build, filesystem, service SID, worker SID/token groups/privileges/integrity, effective ACLs, API return values and GetLastError codes, job limits/accounting, signature/key ID, and exact source commit.
- Tests must execute real Windows security APIs. Mocks and hosted Windows CI alone do not satisfy Win10 19045 acceptance.

## 9. Implementation sequence

B2b.1 — protocol, trust model, threat model, and state machine review.
B2b.2 — broker service identity and protected namespace provisioning design.
B2b.3 — native ACL and no-follow snapshot implementation.
B2b.4 — handle-relative child creation primitive (source stage).
B2b.5 — trusted ancestor handle walker and effective-access checks.
B2b.6 — restricted worker token and suspended Job Object launch.
B2b.7 — asymmetric attestation and verifier.
B2b.8 — durable lease/job recovery and Windows 10 acceptance.

B3 (W14↔W10 integration) must not start until B2b.2–B2b.6 have real implementation and independent Windows acceptance. The W14 hard gate must not be removed by configuration or caller assertion.

## 10. Current evidence and status

- Win10 Pro 10.0.19045 confirmed.
- Current shell is Medium Integrity; Administrators group is deny-only; shell is not elevated.
- Kernel API exports for CreateFileW, GetFileInformationByHandle, Job Object operations, token APIs, and process APIs are present.
- Local nested Job assignment succeeded.
- KILL_ON_JOB_CLOSE terminated a suspended-then-resumed worker after the final Job handle closed.
- A parent and child process were observed in a Job with ActiveProcesses=5; both tested process handles signaled after Job close.

These are isolated API probes only. They do not prove ACL enforcement, restricted-token behavior, broker service identity, cryptographic attestation, full descendant containment, crash recovery, or W14/W10 integration.

Current status: B2b DESIGN CONTRACT RECORDED; BROKER IMPLEMENTATION NOT STARTED; R-04 BLOCKED / NOT PASS; G1 CLOSED.


## 11. Evidence correction — Job accounting structure

The interactive process-tree probe printed `JOB_ACTIVE_PROCESSES=5`, but its local ctypes declaration used 32-bit DWORD fields for the final process counters in JOBOBJECT_BASIC_ACCOUNTING_INFORMATION. On 64-bit Windows those counters are SIZE_T, so the reported ActiveProcesses offset/value is not reliable. Do not cite the value 5 as verified Job accounting. The direct parent and child process-handle waits did return signaled after the Job handle was closed, which remains a valid observation for those two handles. A corrected probe must declare TotalProcesses, ActiveProcesses, and TotalTerminatedProcesses as ctypes.c_size_t and independently enumerate/track a grandchild before claiming full tree coverage.


## 12. Namespace and output DACL profiles — source-only stage

The ACL module now defines two SDDL profile builders for the next broker namespace stage:

- Broker namespace root: owner SYSTEM, protected DACL, SYSTEM full control, worker `GX` (traverse/execute) only. The worker is not granted directory list, create, delete, or ACL control on this parent.
- Separate output root: owner SYSTEM, protected DACL, SYSTEM full control, worker `GRGWGX` with object/container inheritance. This profile intentionally does not grant DELETE, WRITE_DAC, or WRITE_OWNER; broker cleanup remains broker-owned.

Exact profile assertions and Windows-native SDDL parser tests pass in hosted CI run `48358685162` (Windows `29 passed, 1 skipped`; Ubuntu `25 passed, 5 skipped`) at commit `ae0a14f7462ce715bb254fce128c26c59cbaeb4b`.

**Important:** These functions only construct SDDL strings. They do not create directories, establish the protected parent namespace, verify the ancestor path, apply ACLs, hold handles, or prove effective access. Provisioning must still use an atomic security descriptor at directory creation under a trusted pre-provisioned SYSTEM-owned root, followed by handle-based verification. No Win10 19045 LocalSystem acceptance has occurred.

## 13. B2b.3 — atomic child namespace provisioning (source stage)

The ACL module now includes `create_broker_directory(parent_path, child_name, worker_sid, profile=...)`:

1. Requires Windows and a LocalSystem caller; requires an existing absolute NTFS parent and validates the requested child as one inert path component.
2. Opens the configured parent with `FILE_FLAG_BACKUP_SEMANTICS | FILE_FLAG_OPEN_REPARSE_POINT`, requests read-control/attributes/traverse, and uses `FILE_SHARE_READ` only so the held handle does not permit concurrent write/delete sharing.
3. Checks the opened handle is a plain directory (not a reparse point), then reads owner and DACL through `GetSecurityInfo` on the handle. The parent must be SYSTEM-owned, protected, and match the exact broker-namespace DACL (SYSTEM full control; worker traverse/execute only).
4. Converts the selected child SDDL into a security descriptor and passes it in `SECURITY_ATTRIBUTES` to `CreateDirectoryW`, so the child DACL is attached at creation rather than applied afterwards.
5. Opens the child with the same no-write/delete sharing profile, rejects reparse/non-directory handles, and verifies owner, protected-DACL control bit, and exact ACE mask/flags/SID set through `GetSecurityInfo` on the handle.
6. Supports namespace, output, and snapshot-directory profiles. Existing children are rejected; the function does not silently reuse or repair them.

Tests now cover safe single-component names, traversal/ADS/invalid-name rejection, and fail-closed behavior for non-Windows or non-LocalSystem callers.

**Boundaries and unresolved items:** this creates a child only beneath an already provisioned trusted parent; it does not create the initial service root or validate every ancestor component. The configured root and its ancestors remain an installer/service-bootstrap trust prerequisite. The child creation call is path-based `CreateDirectoryW`, not a handle-relative `NtCreateFile`; the parent handle is held and protected while creation occurs, but full ancestor-chain race resistance is not claimed. The hosted Windows runner is not LocalSystem, so it must reject before directory creation; no actual ACL creation/application has been run. Win10 build 19045 acceptance, effective-access probes, SYSTEM owner assignment behavior, reparse/rename race tests, and service bootstrap remain outstanding.

Current stage status: atomic child DACL source added; CI rerun and real LocalSystem Win10 acceptance pending. B2b remains IN PROGRESS; R-04 remains BLOCKED / NOT PASS; W14 HTTP 503 hard gate remains closed.


## 14. B2b.3 hosted CI result and scope

Workflow run `48419232569` on source/test commit `9293b282aabd73ef980db6252000ef2c3ea99f19` completed successfully: Windows Python 3.12 `45 passed, 1 skipped`; Ubuntu Python 3.12 `41 passed, 5 skipped`.

The Windows runner is not LocalSystem. The provisioning test confirms fail-closed behavior for a non-LocalSystem caller and exits before `CreateDirectoryW`. Therefore CI does **not** prove privileged directory creation, owner assignment, ACL application, or handle verification. Those remain dedicated LocalSystem/Win10 19045 acceptance items.

Current stage: B2b.3 source and scoped hosted tests PASS; privileged provisioning NOT RUN; ancestor-chain security and full race resistance NOT VERIFIED. B2b remains IN PROGRESS; R-04 remains BLOCKED / NOT PASS.

## 15. Independent source review — path binding and ancestor-chain blocker

A source review of `create_broker_directory()` identified a security boundary gap that must be resolved before this function can be accepted as trusted namespace provisioning:

- The function opens and verifies `parent_path` using a handle with `FILE_FLAG_OPEN_REPARSE_POINT`, then holds that handle while creating the child.
- The actual creation still calls `CreateDirectoryW(str(parent / child_name), ...)`. This is a second path-based name resolution; the held parent handle is not supplied as the creation root and therefore does not bind the child creation to the exact directory object whose owner/DACL were verified.
- `Path.exists()`, `GetVolumePathNameW()`, and the path-based `CreateFileW()` also do not prove that every ancestor component was opened without following a reparse point. `FILE_FLAG_OPEN_REPARSE_POINT` applies to the final component of that open, not the entire ancestor chain.
- Consequently, a concurrent rename/reparse substitution in an ancestor may cause a path-based operation to resolve through a different namespace than the one intended. The existing parent handle/share mode reduces some races on the final parent object but does not close this ancestor-chain/name-resolution gap.

**Required correction (not yet implemented):**

1. Define one canonical broker root on a fixed NTFS volume and reject device paths, alternate streams, relative paths, and unsupported namespace prefixes.
2. Open the volume root, then walk every component using handle-relative native opens (`NtCreateFile` with `OBJECT_ATTRIBUTES.RootDirectory`, directory-only/open-reparse-point semantics, and an explicit no-reparse policy where supported). Hold each verified ancestor handle for the provisioning transaction.
3. For every component, verify by handle: directory type, no reparse tag, volume identity, file ID, owner, protected DACL, and effective access required by the broker-root policy. Fail closed on unsupported or ambiguous states.
4. Create the child relative to the verified parent handle using `NtCreateFile` with `FILE_CREATE` and a security descriptor supplied at creation. Do not reconstruct the parent path for the create operation.
5. Reopen/read back the created child by handle, verify file ID/volume/owner/protected DACL/ACE profile, and retain the handle until provisioning completes.
6. Add adversarial tests that swap or rename ancestor components, introduce junction/symlink/reparse points at every depth, race path replacement, and verify that creation either lands under the held parent object or fails without creating anything elsewhere.

The native call signatures, structure layouts, NTSTATUS mapping, object-attribute flags, and handle lifetime rules require code review and real Windows validation before implementation is called secure. A path-normalization check or an additional path-based preflight is not an acceptable substitute.

**Status correction:** B2b.3 atomic child provisioning remains SOURCE-ADDED / HOSTED-SCOPED-TESTS-PASS only. The ancestor-chain and path-binding guarantee is NOT VERIFIED; the current path-based creation helper is NOT ACCEPTED as the final trusted-root provisioning primitive. No local Windows state was changed. R-04 remains BLOCKED / NOT PASS; W14 HTTP 503 hard gate remains closed.


## 16. B2b.4 — handle-relative child creation primitive (source stage)

A new isolated module, `execution_host/windows_handle_namespace.py`, introduces a low-level handle-relative directory creation primitive:

- It accepts an already-open parent directory HANDLE; it does not accept or reconstruct a parent path.
- It validates the child as one inert component and supplies a caller-provided security descriptor in `OBJECT_ATTRIBUTES`.
- It calls `NtCreateFile` with `OBJECT_ATTRIBUTES.RootDirectory` set to the supplied parent handle, `FILE_CREATE` (no open/reuse), directory-only and open-reparse-point options, and `OBJ_DONT_REPARSE`.
- It verifies the resulting object is a plain directory, checks that its volume serial matches the parent handle, and invokes the existing handle-based owner/protected-DACL/exact-ACE verifier using a required expected SDDL profile.
- It returns an owning handle wrapper; the caller must retain and close the handle according to the lease lifecycle.

A new test module covers safe/unsafe relative component names, native structure size/alignment invariants, and non-Windows fail-closed behavior. The R-04 workflow now includes this test module.

**Scope limits:** This is only a low-level source-stage primitive. It does not yet open the fixed volume root, walk/verify all ancestors, authenticate the supplied parent handle's provenance, verify effective access, prove the native flags/ctypes layouts on Win10 build 19045, run an adversarial race test, or connect to the service/broker lifecycle. The caller must still prove that the supplied parent handle is the intended trusted directory and keep it open. No call to this primitive has been executed under LocalSystem on Windows 10 19045. No ACL, account, privilege, service, or running process was changed.

**CI:** The workflow was updated to run `tests/test_w14_r04_windows_handle_namespace.py` on Ubuntu and Windows. The new workflow run is pending/not yet observed at the time of this record; source and tests are NOT marked PASS pending CI and Windows native acceptance.

**Status:** Handle-relative child-create source = ADDED; hosted CI = PENDING; real Windows 10 19045 native execution = NOT RUN; complete ancestor-chain protection = NOT IMPLEMENTED; B2b remains IN PROGRESS; R-04 remains BLOCKED / NOT PASS; W14 HTTP 503 hard gate remains closed.


### CI update — handle-relative namespace source stage

Workflow run `48420408573` was observed after the B2b.4 workflow update. Ubuntu Python 3.12 completed SUCCESS with `58 passed, 5 skipped`. At the time of this update, the Windows job was still IN_PROGRESS; no Windows result is inferred from the Ubuntu job. The hosted Windows runner, even if it passes, is not a LocalSystem Win10 19045 acceptance environment. The native `NtCreateFile` execution path remains NOT VERIFIED until its Windows job and dedicated Win10 acceptance are separately inspected.


### B2b.4 source hardening and latest CI state

The handle-relative primitive was hardened after source review:

- It no longer accepts a caller-provided security descriptor or expected SDDL. It requires LocalSystem, validates the worker SID, derives the child descriptor from one of the fixed broker namespace/output/snapshot profiles, and verifies that the supplied parent handle has the exact SYSTEM-owned broker-namespace profile before creating a child.
- It verifies the parent is a plain directory, compares the child and parent volume serials, and checks the created child's owner/protected DACL/exact ACE set through the child handle.
- The non-LocalSystem Windows test now explicitly asserts fail-closed rejection; it does not assume that a hosted Windows runner is non-Windows.

Latest source/test commit under validation: `f858d783e44e217952e40b86d399b4863e44f298`. Workflow run `48420649891`: Ubuntu Python 3.12 job completed SUCCESS; Windows Python 3.12 job was still IN_PROGRESS at the time of this append. No result for the Windows job is inferred.

Even after hosted CI passes, this is not the full ancestor-chain opener. It only creates a child relative to a caller-supplied handle whose broker DACL is checked; the mechanism that safely opens and proves the complete ancestor chain remains NOT IMPLEMENTED. No Win10 19045 LocalSystem native call, race test, or service lifecycle acceptance has run.


### Final hosted CI result — B2b.4 source/test commit

Workflow run `48420649891` completed SUCCESS on both jobs for source/test commit `f858d783e44e217952e40b86d399b4863e44f298`:
- Windows Python 3.12: `62 passed, 1 skipped`.
- Ubuntu Python 3.12: `58 passed, 5 skipped`.

This validates the scoped suite, including Windows import/native descriptor tests and the non-LocalSystem fail-closed path. It does **not** execute `NtCreateFile` in the privileged LocalSystem path: the hosted Windows runner is not the dedicated LocalSystem Win10 19045 acceptance environment. No ancestor-chain walk or adversarial namespace race test is included. The later documentation-only commits do not change the tested source/test files.

**Status:** hosted CI for B2b.4 source/test = PASS at the stated scope; privileged native execution and Win10 19045 acceptance = NOT RUN; complete ancestor-chain protection = NOT IMPLEMENTED; B2b IN PROGRESS; R-04 BLOCKED / NOT PASS.


## 17. B2b.5 — trusted ancestor handle walker (source stage)

Added execution_host/windows_ancestor_walker.py and tests/test_w14_r04_windows_ancestor_walker.py on PR #100.

The walker:
- Accepts only a fixed local-drive absolute broker-root path and rejects UNC/device namespaces, traversal, alternate data streams, ambiguous separators, trailing dot/space, and reserved DOS device components.
- Opens the local NTFS volume root, then opens each path component relative to the preceding directory HANDLE using NtCreateFile, FILE_OPEN, directory-only/open-reparse-point options, and OBJ_DONT_REPARSE; it does not rebuild a parent path for intermediate opens.
- Holds all opened handles in a TrustedAncestorChain until the caller closes the chain.
- Verifies each opened object is a directory, not a reparse point, remains on the same volume, and has a non-empty file ID.
- Uses native AccessCheck separately for each namespace mutation right against both W14 and worker impersonation tokens. It rejects primary tokens and impersonation levels below SecurityImpersonation. The final broker namespace directory must also match the fixed SYSTEM-owned protected broker namespace DACL profile.
- Opens handles with read/write sharing but without delete sharing: this avoids globally blocking ordinary writes to ancestors while preventing new delete/rename opens during the pinned transaction. W14/worker write access is separately rejected by effective-access checks.

Important limitations and acceptance gates:
- This is source-stage implementation, not verified native enforcement. The current CI only tests path parsing, required distinct token inputs, import/structure behavior, and fail-closed platform paths. It does not run the privileged walker.
- The caller must provision real, valid W14 and worker impersonation tokens with the correct impersonation level and keep them alive for the checks. Token provenance, restricted-token construction, and broker service lifecycle are not yet implemented.
- The Windows hosted runner is Windows Server 2025, not Windows 10 Pro build 19045, and is not LocalSystem. No privileged NtCreateFile ancestor walk or AccessCheck acceptance has run on the target PC.
- Adversarial ancestor rename/substitution, junction/symlink/reparse insertion at every depth, concurrent mutation races, and proof of no side effects on failure remain NOT RUN.
- The walker does not itself create the broker root. It assumes the leaf namespace already exists and verifies its exact broker DACL before returning.
- AccessCheck results are meaningful only for the exact token handles supplied. The broker must derive those handles from authenticated W14 and worker process identities, not from caller-provided handles or SIDs.

Hosted CI run 48423189538 on the source/test version requiring explicit impersonation-token handles completed SUCCESS: Windows Python 3.12 76 passed, 2 skipped; Ubuntu Python 3.12 73 passed, 5 skipped. This validates the latest scoped suite, including parser and fail-closed contracts, but does not execute the privileged ancestor walker or native AccessCheck path.

Status: B2b.5 source ADDED; earlier scoped hosted tests PASS; latest impersonation-token hardening hosted CI PASS at scoped test level; Win10 19045 LocalSystem native acceptance NOT RUN; adversarial race acceptance NOT RUN; B2b IN PROGRESS; R-04 BLOCKED / NOT PASS; W14 HTTP 503 hard gate remains closed.


## 18. B2b.5 AccessCheck API binding correction

A source review found that the first AccessCheck implementation imported the generic advapi loader, which did not declare GetSecurityInfo's native argument and return types. This was unsafe on 64-bit Windows because ctypes could default to integer-width argument handling for HANDLE/pointer values.

Correction:
- _verify_no_write_access() now obtains (kernel, advapi) from windows_workspace_acl._configure_namespace_apis(), which declares the handle-based GetSecurityInfo signature and return type.
- The returned kernel.LocalFree is used for the security descriptor allocated by GetSecurityInfo.
- The AccessCheck signature is explicitly declared with a pointer to _GENERIC_MAPPING.
- Added unit coverage for primary-token rejection, insufficient impersonation level, accepted SecurityImpersonation token, and a mocked handle-security path that verifies both W14 and worker token handles are checked against every forbidden directory mutation right.

Test evidence:
- Run 48424306568 (pre-fix mock test) failed on Ubuntu because the test monkeypatched the helper on the wrong module; the source API correction itself was not the failure. Test was corrected to patch the helper at its defining module.
- Run 48424419272 completed both jobs successfully: Windows Python 3.12 81 passed, 2 skipped; Ubuntu Python 3.12 78 passed, 5 skipped.
- The mocked test validates Python-level API wiring and that both principals/rights are passed to AccessCheck. It does NOT execute the Windows native AccessCheck implementation with real tokens or handles.

Status: AccessCheck API binding source correction and scoped tests PASS. Real LocalSystem Win10 19045 native acceptance, actual broker-created impersonation tokens, and adversarial ancestor race tests remain NOT RUN. B2b remains IN PROGRESS; R-04 BLOCKED / NOT PASS; G1 CLOSED.


## 19. B2b.5 handle lifetime and relative-open regression coverage

Additional tests now exercise the Python/native-call contract without requiring a privileged machine:
- Ancestor-chain handles remain open until explicit close, close in reverse order, and close idempotently.
- The child-open call passes the exact supplied parent HANDLE as OBJECT_ATTRIBUTES.RootDirectory, keeps the child name as one relative component, and includes OBJ_DONT_REPARSE and FILE_OPEN_REPARSE_POINT.
- Directory identity verification rejects reparse-point handles and volume-serial changes before continuing.
- Combined with the prior tests, coverage includes canonical path parsing, token-type/impersonation-level requirements, both-principal AccessCheck invocation, and fail-closed non-Windows behavior.

Latest hosted CI run 48424828206 completed successfully:
- Windows Python 3.12: 85 passed, 2 skipped.
- Ubuntu Python 3.12: 82 passed, 5 skipped.

The first run for the newly added tests (48424810199) failed because the test module had not yet imported ctypes.wintypes; the import was added and the corrected run above passed.

These tests use mocked native calls for the handle-relative and AccessCheck contract. They do not constitute privileged LocalSystem execution, a real NTFS ancestor walk, or adversarial concurrent rename/reparse acceptance on Windows 10 build 19045.

Status: B2b.5 source and scoped hosted regression suite PASS; native Win10 19045 LocalSystem acceptance and adversarial race acceptance NOT RUN. B2b IN PROGRESS; R-04 BLOCKED / NOT PASS; G1 CLOSED.


## 20. B2b.5 LocalSystem-only native acceptance harness

Added tests/test_w14_r04_windows_ancestor_acceptance.py and included it in the R-04 workflow.

The harness is deliberately gated on Windows + LocalSystem:
- On non-Windows and non-LocalSystem hosts it skips with an explicit reason. It does not request elevation, change local privileges, create accounts, install a service, or alter machine ACLs.
- In a LocalSystem test process it creates a temporary NTFS directory tree and applies the fixed SYSTEM-owned broker namespace DACL to the leaf.
- It creates two distinct impersonation tokens from the LocalSystem test token using CreateRestrictedToken with DISABLE_MAX_PRIVILEGE and WRITE_RESTRICTED, adding a synthetic worker SID as the restricting SID. This is only a native API acceptance fixture; it is NOT the production W14/worker identity provisioning design.
- Native walk/rename test opens the full ancestor chain and attempts to rename an ancestor from another thread while the handles remain open. It requires ERROR_SHARING_VIOLATION while pinned and successful rename after the chain closes.
- Reparse test creates a directory symlink where permitted and requires the walker to fail closed when that component is encountered.
- Temporary handles and tokens are closed; the temporary tree is removed in cleanup.

Hosted CI run 48425503907 completed SUCCESS:
- Windows Server hosted runner: 85 passed, 4 skipped.
- Ubuntu hosted runner: 82 passed, 7 skipped.
- The LocalSystem-only native tests were skipped on hosted Windows because that runner is not LocalSystem; both native acceptance cases were also skipped on Ubuntu. Therefore this run validates collection and skip gating, NOT the native walker, AccessCheck, rename pinning, or reparse rejection behavior.

Acceptance requirement remains: run this harness on Windows 10 Pro build 19045 as LocalSystem in an isolated acceptance environment, inspect the actual OS errors and evidence, and then add additional adversarial race cases. Do not claim race resistance until that execution succeeds.

Status: native acceptance harness ADDED; hosted CI PASS at collection/skip-gate scope; native Win10 19045 LocalSystem execution NOT RUN; adversarial race acceptance NOT RUN. B2b IN PROGRESS; R-04 BLOCKED / NOT PASS; G1 CLOSED.


## 21. B2b.5 LocalSystem guard and distinct-principal acceptance hardening

The LocalSystem-only harness guard was hardened:
- Non-Windows runners skip the native acceptance tests.
- Windows runners skip only when the process token is positively identified as non-LocalSystem.
- An error while querying the process identity now fails the test instead of being converted into a skip. This prevents a broken identity probe from silently suppressing the native acceptance suite.

The native token fixture now creates two distinct impersonation tokens with different restricting SIDs:
- W14 test token: a synthetic restricting SID absent from the broker namespace DACL.
- Worker test token: the configured worker SID, which has traverse-only access in the broker namespace DACL.
- Both tokens are derived from the LocalSystem test process using DISABLE_MAX_PRIVILEGE and WRITE_RESTRICTED. This is a controlled AccessCheck fixture only, not production identity provisioning.

The native ancestor pinning coverage now checks rename attempts against both the intermediate ancestor directory and the broker leaf while the complete handle chain is held. Both must fail with ERROR_SHARING_VIOLATION; both renames must succeed after the chain is closed.

CI evidence for PR head d94cef1e12b8ee8a69d2fc103d47d2e8ec3e7855, run 48426675412:
- Windows Python 3.12: 87 passed, 5 skipped.
- Ubuntu Python 3.12: 84 passed, 8 skipped.
- Windows hosted runner is not LocalSystem; LocalSystem-only native acceptance remains skipped. These results validate the guard and test suite, not the native privileged operations.

Intermediate failures were test harness issues and are retained in CI history:
- Run 48426215013: test initially expected a LocalSystem skip message but did not force the Windows branch.
- Run 48426324738 and 48426470359: subsequent test revisions patched the underlying module rather than the imported probe binding, and Linux lacks ctypes.WinDLL.
- The guard tests now patch the probe binding used by the test module and force only the platform branch under test. The corrected run above passes both platforms.

Status: LocalSystem guard and native test harness contract PASS in hosted CI; actual Win10 19045 LocalSystem execution NOT RUN; real concurrent ancestor rename/reparse race acceptance NOT RUN. B2b IN PROGRESS; R-04 BLOCKED / NOT PASS; G1 CLOSED.


## 22. Win10 19045 LocalSystem acceptance runner

Added scripts/work70/run_r04_ancestor_acceptance.ps1 as a guarded runner for the native acceptance suite.

The runner:
- Requires explicit RepoRoot, PythonExe, EvidenceDir, and ExpectedCommit.
- Requires Windows build 19045 and an already-running process whose user SID is S-1-5-18 (LocalSystem).
- Requires the Git checkout to be clean and HEAD to equal ExpectedCommit.
- Verifies the Python executable and required source files exist.
- Runs only tests/test_w14_r04_windows_ancestor_acceptance.py.
- Writes a PowerShell transcript, JUnit XML, and JSON metadata under the caller-specified EvidenceDir.
- Does not elevate, create a scheduled task/service, change accounts, alter ACLs, change privileges, or touch the existing ROOM-HOP services.

Example invocation from an already-authorized LocalSystem process (the command does not create that process or grant SYSTEM access):

powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/work70/run_r04_ancestor_acceptance.ps1 -RepoRoot D:\ROOM-HOP-ACCEPTANCE\r04-b2-win10-20261209 -PythonExe D:\ROOM-HOP-ACCEPTANCE\.venv\Scripts\python.exe -EvidenceDir D:\ROOM-HOP-ACCEPTANCE\evidence\r04-native -ExpectedCommit <exact-clean-checkout-commit>

Exit behavior:
- 0: pytest PASS.
- pytest's nonzero exit code: test FAIL.
- 90: runner BLOCKED by OS, identity, provenance, or setup guard.

The script has a Windows CI PowerShell parser check. A successful parse validates syntax only; it does not execute the runner under LocalSystem. Use only an already-authorized isolated LocalSystem test context. Do not install a service or create a SYSTEM scheduled task merely to make this acceptance pass.

Acceptance is still outstanding on Windows 10 Pro build 19045 under LocalSystem. Until that run produces inspectable transcript, JUnit, JSON metadata, OS error codes and test outcomes, B2b.5 native acceptance remains NOT RUN.


## 23. Acceptance-runner parser CI evidence

Workflow run 48427266804 on commit 7451260011e11bdde69822af5a7e37a816e0367a completed SUCCESS:
- Windows Python 3.12 job: PowerShell AST parser step SUCCESS; R-04 scoped suite 87 passed, 5 skipped.
- Ubuntu Python 3.12 job: PowerShell parser step correctly SKIPPED by platform condition; R-04 scoped suite 84 passed, 8 skipped.
- The parser step proves the .ps1 file parses on the hosted Windows PowerShell runtime. It does not run the script, does not validate the LocalSystem identity guard on Win10 19045, and does not execute the native acceptance cases.


## 24. B2b.5 native acceptance coverage expansion — source/CI only

Added two LocalSystem-only native acceptance cases to tests/test_w14_r04_windows_ancestor_acceptance.py:

1. Reparse-point rejection at each of the three broker path components (level0, level1, broker leaf). Each case substitutes that component with a directory symlink pointing to a structurally valid target subtree and requires the handle-relative walker to fail closed.
2. Concurrent ancestor substitution pressure: eight attacker threads each attempt 32 renames while the trusted ancestor chain is pinned. Every attempt must fail with ERROR_SHARING_VIOLATION; a control rename must succeed after the chain is closed.

Hosted CI run 48428213303 on source commit b0efdfa03a5874d428c9c68bd50a2fcb1bfe17da completed SUCCESS:
- Windows Server hosted runner: 87 passed, 7 skipped.
- Ubuntu hosted runner: 84 passed, 10 skipped.
- The LocalSystem-only native cases remain skipped on hosted Windows because its process identity is not LocalSystem; Ubuntu skips Windows-native tests. Thus the added cases are collected and gated correctly, but their native operations have NOT been executed.

Limitations remain:
- No Win10 Pro build 19045 LocalSystem execution.
- No observed native per-depth reparse rejection, concurrent rename behavior, or AccessCheck result on target OS.
- The race test covers concurrent rename pressure while handles are pinned; it is not a proof against all possible reparse, hardlink, mount-point, ancestor substitution, kernel/filesystem, or privileged attacker scenarios.
- The tests are an acceptance harness, not production broker identity provisioning.

Status: expanded native acceptance source and hosted suite PASS; native Win10 19045 LocalSystem acceptance NOT RUN; B2b IN PROGRESS; R-04 BLOCKED / NOT PASS; G1 CLOSED. Do not proceed to B2b.6 or B3 before native acceptance is executed and reviewed.


### Addendum to §24 — no-follow reparse error normalization

The per-depth reparse test now accepts either of the two intended native fail-closed outcomes:
- The walker opens the reparse-point object and its handle attribute query returns ancestor_is_reparse_point.
- Native name parsing rejects the reparse point before a handle is returned and the NTSTATUS maps to Win32 ERROR_REPARSE_TAG_INVALID (4390).

The test does not accept arbitrary path-not-found or generic errors as evidence of reparse rejection.

Corrected hosted CI run 48428523247 on test commit 5084e98b77cf3b1d07b2171a7c1eea2ac239ee0c completed SUCCESS:
- Windows Server: 87 passed, 7 skipped.
- Ubuntu: 84 passed, 10 skipped.
Native LocalSystem cases remain skipped on hosted Windows. This correction validates the intended error contract in the harness; it is not native target-machine execution.
