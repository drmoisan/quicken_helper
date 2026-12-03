# Writer Text After the Fix (Issue #36, [P3-T3])

Timestamp: 2026-12-03T01-34
Command: env -u VIRTUAL_ENV poetry run python SCRATCH/issue-36-writer-text.py
EXIT_CODE: 0
Output Summary: Same records as `writer-text.before.2026-12-03T01-32.md`, after the writer fix. Every parseable date is written `D01/02/2025`; `bad` stays `Dbad`; tags are written as `LFood/Trip`, `L/Trip`, and `SFood/Trip`; the Merge record writes `D01/02/2025` and `SFood/Trip` with no `E` line and no rationale text.

### date iso-text
```text
!Type:Bank
D01/02/2025
T1
^
```
### date quicken-two-digit-year
```text
!Type:Bank
D01/02/2025
T1
^
```
### date date-object
```text
!Type:Bank
D01/02/2025
T1
^
```
### date us-text-control
```text
!Type:Bank
D01/02/2025
T1
^
```
### date unparseable-control
```text
!Type:Bank
Dbad
T1
^
```
### tag category-and-tag
```text
!Type:Bank
D01/02/2025
T1
LFood/Trip
^
```
### tag tag-without-category
```text
!Type:Bank
D01/02/2025
T1
L/Trip
^
```
### tag split-tag
```text
!Type:Bank
D01/02/2025
T-1
SFood/Trip
$-1
^
```
### merge excel-split
```text
!Account
NChecking
TBank
^
!Type:Bank
D01/02/2025
T-5
SFood/Trip
$-5
^
```
