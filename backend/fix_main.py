#!/usr/bin/env python3
"""Script to fix main.py by truncating duplicate content"""

with open('app/main.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

# Find the first occurrence of 'app.include_router(users_router)'
clean_end = None
for i, line in enumerate(lines):
    if 'app.include_router(users_router)' in line:
        clean_end = i + 1  # Include this line
        break

if clean_end:
    with open('app/main.py', 'w', encoding='utf-8') as f:
        f.writelines(lines[:clean_end])
    print(f'Successfully truncated main.py to {clean_end} lines')
else:
    print('ERROR: Could not find ending marker')
