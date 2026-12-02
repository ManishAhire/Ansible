import yaml                              # load the YAML library

with open("servers.yml") as f:           # open the file, close it automatically
    data = yaml.safe_load(f)             # read it into Python data

name = "web1"
# f-string: {name} is replaced by its value
print(f"{name} is ready")
