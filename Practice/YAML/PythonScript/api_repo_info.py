import json
import ssl
import urllib.error
import urllib.request

import certifi

url = "https://api.github.com/repos/ansible/awx"

try:
    request = urllib.request.Request(
        url, headers={"User-Agent": "learning-script"})

    context = ssl.create_default_context(cafile=certifi.where())
    with urllib.request.urlopen(request, timeout=10, context=context) as response:
        data = json.load(response)
        full_name = data['full_name']
        default_branch = data['default_branch']
        stargazers_count = data['stargazers_count']

        print(
            f'Repository: {full_name} \nDefault branch: {default_branch}\nStars: {stargazers_count}')
except urllib.error.HTTPError as e:
    print(f"HTTP error: {e.code} {e.reason}")
except urllib.error.URLError as e:
    print(f"Connection error: {e.reason}")
except (json.JSONDecodeError, KeyError) as e:
    print(f"Unexpected response format: {e}")
