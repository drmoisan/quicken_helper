# Writer Text Before the Fix (Issue #36, [P3-T1])

Timestamp: 2026-12-03T01-32
Command: env -u VIRTUAL_ENV poetry run python SCRATCH/issue-36-writer-text.py
EXIT_CODE: 0
Output Summary: Text written by `legacy_write(None, None, io.StringIO(), record)` for the [P3-T1] date, tag, and Merge records before the writer fix. Dates are written verbatim (`D2025-01-02`, `D01/02'25`); tags are omitted (`LFood`, no `L` line for a tag without a category, `SFood`); the Merge record writes `D2025-01-02` and `SFood`.

### date iso-text
```text
!Type:Bank
D2025-01-02
T1
^
```
### date quicken-two-digit-year
```text
!Type:Bank
D01/02'25
T1
^
```
### date date-object
```text
!Type:Bank
D2025-01-02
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
LFood
^
```
### tag tag-without-category
```text
!Type:Bank
D01/02/2025
T1
^
```
### tag split-tag
```text
!Type:Bank
D01/02/2025
T-1
SFood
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
D2025-01-02
T-5
SFood
$-5
^
```
