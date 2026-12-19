import sys
from pathlib import Path

import yaml

base_dir = Path(__file__).parent
servers_file = base_dir / "servers.yml"
output_file = base_dir / "enabled_servers.json"

def load_yaml(path):
    try:
        with open(servers_file) as f:
            data = yaml.safe_load(f)
    except FileNotFoundError:
        print("servers.yml not found in the current folder")
        sys.exit(1)

def check_server(server):
    """Return a list of problem messages for one server (empty list = fine)."""
    problems = []
    # TODO: name must be non-empty text
    # TODO: port must be a number
    # TODO: enabled must be a real boolean
    return problems


def main():
    # TODO: read the file name from sys.argv[1]
    # TODO: load it, loop over data["servers"]
    # TODO: print "OK: <name>" or "PROBLEM: <name> - <message>"
    # TODO: print a summary, then exit 0 (no problems) or 1 (any problems)
    ...


main()