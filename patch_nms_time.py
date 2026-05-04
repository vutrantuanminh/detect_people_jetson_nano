#!/usr/bin/env python3
# patch_nms_time.py — Increase NMS time limit for Jetson Nano
general_py = '/home/oc/people_counter/yolov5/utils/general.py'

with open(general_py, 'r') as f:
    content = f.read()

# Increase NMS time limit from 0.3s to 3.0s for Jetson Nano
old = 't_limit = 0.03 * bs / 16'
new = 't_limit = 0.3 * bs / 16  # Increased for Jetson Nano'

if old in content:
    content = content.replace(old, new)
    print('NMS time limit patched!')
else:
    # Try alternate form
    import re
    content2 = re.sub(r't_limit\s*=\s*[\d.]+\s*\*\s*bs\s*/\s*16', 't_limit = 0.3 * bs / 16  # Increased for Jetson', content)
    if content2 != content:
        content = content2
        print('NMS time limit patched (alternate form)!')
    else:
        print('Could not find t_limit, searching for context...')
        for i, line in enumerate(content.split('\n')):
            if 't_limit' in line:
                print('  Line {}: {}'.format(i+1, line))

with open(general_py, 'w') as f:
    f.write(content)

print('Done!')
