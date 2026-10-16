#!/usr/bin/env bash
# Bring up a virtual CAN interface for the SAPP testbed.
set -e
sudo modprobe vcan
sudo ip link add dev vcan0 type vcan 2>/dev/null || echo "vcan0 already exists"
sudo ip link set up vcan0
echo "[+] vcan0 is up:"
ip -br link show vcan0
