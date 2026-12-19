import yaml
import sys
from pathlib import Path
import json


base_dir = Path(__file__).parent
servers_file = base_dir / "servers.yml"
output_file = base_dir / "enabled_servers.json"

try:
    with open(servers_file) as f:
        data = yaml.safe_load(f)
except FileNotFoundError:
    print("servers.yml not found in the current folder")
    sys.exit(1)

enabled_count = 0
enabled_servers = []

for server in data['servers']:

    if server['enabled']:
        enabled_count += 1
        status = "enabled"
        enabled_servers.append(server['name'])
    else:
        status = "disabled"

    print(f'{server['name']}: port {server['port']}, {status}')

print(f'Enabled servers: {enabled_count}')

report = {
    "enabled_count": enabled_count,
    "enabled_servers": enabled_servers
}

with open(output_file, "w") as f:
    json.dump(report, f, indent=2)
