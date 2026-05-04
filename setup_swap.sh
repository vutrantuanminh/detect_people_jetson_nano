#!/bin/bash
# setup_swap.sh — Add 4GB swap to Jetson Nano to prevent OOM crashes

echo "=== Setting up 4GB swap file ==="

# Check if swap already exists
if swapon --show | grep -q '/swapfile'; then
    echo "Swap already configured!"
    free -h
    exit 0
fi

# Create 4GB swap file
sudo fallocate -l 4G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile

# Make permanent across reboots
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab

echo "=== Swap setup complete ==="
free -h
swapon --show
