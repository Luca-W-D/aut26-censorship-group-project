#!/usr/bin/env bash
# One-time setup for an Amazon Linux 2023 EC2 instance. Safe to re-run.
#
#   bash setup.sh chicago        # install deps, then smoke-test chicago's resolvers
#
# Then start the collector in tmux (runs at 00:00, 03:00, 06:00 ... UTC):
#   tmux new -s collector 'python3 collector.py --location chicago --port 60615 --interval-min 180 --align 2>&1 | tee -a logs/collector.log'
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOCATION="${1:?usage: bash setup.sh <location>   (one of: $(cd "$DIR/locations" && ls *.json | sed 's/\.json$//' | tr '\n' ' '))}"
[ -f "$DIR/locations/$LOCATION.json" ] || { echo "no such location: $DIR/locations/$LOCATION.json"; exit 1; }
PORT="${PORT:-60615}"     # collector API port; override with PORT=1234 bash setup.sh ...
PY="$(command -v python3)"

echo "==> Installing system packages"
sudo dnf install -y python3-pip bind-utils tmux     # bind-utils gives us dig for manual checks

echo "==> Installing Python packages (user-local)"
"$PY" -m pip install --user --upgrade dnspython 'httpx[http2]'

echo "==> Setting timezone to UTC (keeps timestamps consistent across locations)"
sudo timedatectl set-timezone UTC

echo "==> Opening TCP $PORT (collector API) in iptables"
# AL2023 ships with no host firewall rules (INPUT policy ACCEPT), so this mostly matters if
# something else adds rules later. The EC2 security group must ALSO allow TCP $PORT inbound.
sudo dnf install -y iptables-nft iptables-services
sudo iptables -C INPUT -p tcp --dport "$PORT" -j ACCEPT 2>/dev/null \
  || sudo iptables -I INPUT -p tcp --dport "$PORT" -j ACCEPT
sudo iptables-save | sudo tee /etc/sysconfig/iptables >/dev/null   # persist across reboots
sudo systemctl enable --now iptables

mkdir -p "$DIR/data" "$DIR/logs"

echo "==> Smoke test: $LOCATION's resolvers"
"$PY" "$DIR/smoke.py" --location "$LOCATION" || echo "!!  some queries failed (see above)"

[ -f "$DIR/domains.txt" ] || echo "!!  $DIR/domains.txt not found (see build_sample.py)"
echo "==> Done. Start collecting with:"
echo "    cd $DIR && tmux new -s collector '$PY collector.py --location $LOCATION --port $PORT --interval-min 180 --align 2>&1 | tee -a logs/collector.log'"
