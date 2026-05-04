#!/bin/bash
# Script to restart People Counter on Jetson Nano
JETSON_IP="172.23.3.86"
JETSON_PW="tuanminh"
INITIAL_IN=${1:-0}

if [ "$INITIAL_IN" -eq 0 ]; then
    echo "Restarting People Counter on Jetson Nano ($JETSON_IP) - AUTO-RESUMING from last state..."
else
    echo "Restarting People Counter on Jetson Nano ($JETSON_IP) - RESETTING/OVERRIDING IN=$INITIAL_IN..."
fi

echo "Syncing local files to Jetson Nano..."
sshpass -p "$JETSON_PW" rsync -avz -e "ssh -o StrictHostKeyChecking=no" --exclude 'counter.db' --exclude '__pycache__' --exclude '.git' /home/oc/Downloads/project_elcom/detect_people/ oc@$JETSON_IP:/home/oc/people_counter/

sshpass -p "$JETSON_PW" ssh -o StrictHostKeyChecking=no oc@$JETSON_IP 'bash -s' "$INITIAL_IN" << 'EOF'
    INITIAL_IN=$1
    pkill -9 -f "python3 main.py" 2>/dev/null
    sleep 2
    cd /home/oc/people_counter
    # rm -f counter.db (REMOVED to preserve logs)
    
    # Auto-detect first available camera
    CAM_ID=$(ls /dev/video* 2>/dev/null | head -n 1 | grep -o '[0-9]*$')
    if [ -z "$CAM_ID" ]; then CAM_ID=0; fi
    echo "Detected camera: /dev/video$CAM_ID"
    
    nohup python3 main.py --source $CAM_ID --no-display --dashboard --initial-in $INITIAL_IN > /tmp/people_counter.log 2>&1 &
    echo "Started with PID: $!"
EOF

echo "Done. Waiting for dashboard to initialize..."
sleep 2
echo "Dashboard (UI first, video link later): http://$JETSON_IP:5000"
