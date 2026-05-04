#!/usr/bin/env python3
# patch_nms.py — Patch YOLOv5 NMS to use pure PyTorch (no torchvision C++ ops)
import re

general_py = '/home/oc/people_counter/yolov5/utils/general.py'

with open(general_py, 'r') as f:
    content = f.read()

# Check if already patched
if 'def torch_nms(' in content:
    print('Already patched! Skipping.')
    exit(0)

# 1. Replace torchvision.ops.nms call with torch_nms call
old_nms = '        i = torchvision.ops.nms(boxes, scores, iou_thres)  # NMS'
new_nms = '        i = torch_nms(boxes, scores, iou_thres)  # pure PyTorch NMS'

if old_nms not in content:
    print('ERROR: Could not find NMS call to patch!')
    print('Line context:')
    for i, line in enumerate(content.split('\n')):
        if 'torchvision' in line and 'nms' in line:
            print('  Line {}: {}'.format(i+1, line))
    exit(1)

content = content.replace(old_nms, new_nms)

# 2. Add torch_nms function just before non_max_suppression
torch_nms_fn = '''
def torch_nms(boxes, scores, iou_threshold):
    """Pure PyTorch NMS — replaces torchvision.ops.nms for Jetson Nano."""
    order = scores.argsort(descending=True)
    keep = []
    while order.numel() > 0:
        i = order[0].item()
        keep.append(i)
        if order.numel() == 1:
            break
        b = boxes[order[1:]]
        xi1 = torch.max(boxes[i, 0], b[:, 0])
        yi1 = torch.max(boxes[i, 1], b[:, 1])
        xi2 = torch.min(boxes[i, 2], b[:, 2])
        yi2 = torch.min(boxes[i, 3], b[:, 3])
        inter = (xi2 - xi1).clamp(0) * (yi2 - yi1).clamp(0)
        area_i = (boxes[i, 2] - boxes[i, 0]) * (boxes[i, 3] - boxes[i, 1])
        area_b = (b[:, 2] - b[:, 0]) * (b[:, 3] - b[:, 1])
        union = area_i + area_b - inter
        iou = inter / union.clamp(min=1e-6)
        order = order[1:][iou <= iou_threshold]
    return torch.tensor(keep, dtype=torch.long)


'''

content = content.replace('def non_max_suppression(', torch_nms_fn + 'def non_max_suppression(', 1)

with open(general_py, 'w') as f:
    f.write(content)

print('Patch applied successfully!')
print('Verifying...')
with open(general_py, 'r') as f:
    lines = f.readlines()

for i, line in enumerate(lines):
    if 'torch_nms' in line or 'torchvision.ops.nms' in line:
        print('  Line {}: {}'.format(i+1, line.rstrip()))

print('Done!')
