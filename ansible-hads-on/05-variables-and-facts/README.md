# 05 · Variables and facts

## Goal
Remove hard-coded values from the playbook with **variables**, and use **facts** (information Ansible collects about each host) to make output dynamic.

## Why variables?
In lesson 04, `deploy` appeared five times. If the username changes, there are five places to edit. With a variable, the value is defined once.

> iOS comparison: replacing a hard-coded string with a `let` constant or a config value.

## Concepts

### Defining and using variables
```yaml
vars:
  app_user: deploy
  packages:
    - tree
    - htop
  scripts_dir: "/home/{{ app_user }}/scripts"   # a variable built from another variable
```
`{{ variable }}` inserts the value (Jinja2). Variables work in module arguments **and** in task names.

### The quoting rule
If a value **starts** with `{{`, quote the whole value:
```yaml
name: {{ app_user }}          # ❌ YAML reads { as the start of a dictionary
name: "{{ app_user }}"        # ✅
path: /home/{{ app_user }}    # ✅ works, because it starts with "/"
```
And without `{{ }}` it is **not** a variable: `path: scripts_dir` is the literal text `scripts_dir`.

### Extra vars (`-e`)
`-e` / `--extra-vars` passes variables when you run the playbook. Extra vars have the **highest priority**: they beat every other place a variable can be defined.

| Form | Example | Use |
|---|---|---|
| `key=value` | `-e "app_user=builder"` | Simple text values (always strings) |
| JSON | `-e '{"packages": ["tree", "curl"]}'` | Lists, numbers, true/false |
| File | `-e @vars/dev.yml` | Many variables, per environment |

Used for one-off runs, CI/CD pipelines (e.g. passing a version number) and AWX surveys (survey answers reach the playbook as extra vars). Watch out: a typo like `-e "app_usr=builder"` silently does nothing.

### Facts
`TASK [Gathering Facts]` runs the `setup` module and stores the results in `ansible_facts`:
```yaml
"{{ ansible_facts['distribution'] }}"              # Ubuntu
"{{ ansible_facts['memtotal_mb'] }}"               # 7840
"{{ ansible_facts['default_ipv4']['address'] }}"   # 172.17.0.2 (nested value)
```
Explore facts with an ad-hoc command and a filter, instead of dumping all of them:
```bash
ansible target1 -m ansible.builtin.setup -a "filter=ansible_distribution*"
```

### Useful extras
- `inventory_hostname`: the host's name as written in the inventory (`target1`).
- `ansible.builtin.debug`: prints a message (`msg:`) or a variable (`var:`).
- `| default('none')`: a Jinja2 **filter** that gives a fallback value if the variable doesn't exist (filters are covered later).

## The playbook: [`setup_basics.yml`](setup_basics.yml)

Changes from lesson 04:
- `vars:` with `app_user`, `packages` and `scripts_dir`, and **every** hard-coded value replaced.
- `apt` receives the whole list: `name: "{{ packages }}"` (one apt run, not one per package).
- Task names use variables (`Ensure user {{ app_user }} exists`), so the log shows what really happened.
- A `debug` task prints facts for each host.

## Results

**Debug output**
```
TASK [Print the facts]
ok: [target1] => { "msg": "target1 runs Ubuntu 26.04 with 7840 MB RAM, IP 172.17.0.2" }
ok: [target2] => { "msg": "target2 runs Ubuntu 26.04 with 7840 MB RAM, IP 172.17.0.3" }
```

**Normal run**: `ok=7 changed=1`
The only change was the README.txt task: an earlier buggy run had given deploy's README.txt to another user. Ansible noticed that the owner no longer matched and fixed it. This is idempotency repairing **drift**.

**Run with `-e "app_user=builder"`**
```
TASK [Ensure user builder exists] ................ changed
TASK [Ensure /home/builder/scripts directory exists] changed
TASK [Ensure README.txt exists in scripts folder]  changed

PLAY RECAP
target1 : ok=7  changed=3  unreachable=0  failed=0
target2 : ok=7  changed=3  unreachable=0  failed=0
```
Everything followed the new value: a new user, a new folder and a new file, and deploy's files were not touched.

Clean up:
```bash
ansible all -b -m ansible.builtin.user -a "name=builder state=absent remove=true"
```

## Mistakes I made (and fixed)

1. **`path: scripts_dir` without `{{ }}`** created a folder literally named `scripts_dir` in the module's working folder, `/home/ansible` (the `env.PWD` fact confirmed it). `dest:` was also still hard-coded to `/home/deploy/...`. A test run with `-e app_user=builder` then gave **deploy's** README.txt to builder. That is how hard-coded values cause real damage.
   **Lesson:** after adding variables, run once with a different `-e` value to prove nothing is still hard-coded.
2. **`loop` on `apt`**: works, but runs apt once per package. Modules that accept a list should get the list.
3. **Multi-line `msg`**: dashes typed *inside* one quoted string are printed as text (`- with ... - IP`). Use either one string, or a real YAML list with one item per line.

## Question: why does the fact show `172.17.0.2` when the inventory uses `127.0.0.1`?

```
Mac                                   Docker Desktop VM
────                                  ──────────────────────────────────────
127.0.0.1:2222 ──── port publish ───► target1  eth0 172.17.0.2 : 22
127.0.0.1:2223 ──── port publish ───► target2  eth0 172.17.0.3 : 22
                                      (bridge network 172.17.0.0/16, gateway 172.17.0.1)
```
- `172.17.0.x` is the container's **own** IP on Docker's internal bridge network. Facts report what the machine sees **from the inside**.
- On macOS, Docker runs inside a small VM, so the Mac can't reach `172.17.x.x` directly. It reaches the containers through the published ports on `127.0.0.1`.
- **Ansible connects using the inventory** (`ansible_host` + `ansible_port`), never using facts. Facts are only collected **after** the connection works.

## Other facts worth noticing
| Fact | Value | Meaning |
|---|---|---|
| `hostname` | `9fb87e0b7546` | The container ID is the hostname. `inventory_hostname` (`target1`) is Ansible's name for it |
| `memtotal_mb` | 7840 | The memory of the Docker Desktop VM, not the Mac's |
| `virtualization_type` | `docker` | Ansible detects it is running in a container |
| `service_mgr` | `sleep` | No systemd in these containers, so service management will need care in later lessons |

## What I learned
- Variables remove duplication, but only where you actually use `{{ }}`.
- Extra vars (`-e`) win over everything, which makes them good for testing and for AWX surveys.
- Facts describe each host from the inside. Ansible connects using the inventory.
- `debug` and a fact filter are the quickest way to see what Ansible knows about a host.
- Dumping all facts (`debug: var: ansible_facts`) is fine for exploring once, but too noisy to keep in a playbook.
