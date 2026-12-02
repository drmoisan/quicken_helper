Timestamp: 2026-12-02T14-50
Command: gh api repos/<action>/commits/<tag> --jq .sha (one call per action and tag)
EXIT_CODE: 0
Output Summary:
- actions/checkout v7.0.1: 3d3c42e5aac5ba805825da76410c181273ba90b1
- actions/setup-python v7.1.0: 6d4fd22b20465ccc0f7354476588e8df7c9ca0e0
- actions/cache v6.1.0: 55cc8345863c7cc4c66a329aec7e433d2d1c52a9
- actions/upload-artifact v7.0.2: cf430e030ddbb5b0abf93d22962f4752f3646cd9
- Each SHA above equals the SHA pinned for that action in .github/workflows/ (see the uses lines below).
-       2 uses: actions/cache@55cc8345863c7cc4c66a329aec7e433d2d1c52a9 # v6.1.0
-       4 uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
-       2 uses: actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0 # v7.1.0
-       1 uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9 # v7.0.2
- Acceptance criterion: AC-5
