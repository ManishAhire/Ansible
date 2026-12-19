# 05 · Variables and facts

> 🚧 **In progress.** The playbook here is still a copy of lesson 04. I will refactor it and fill in the results below.

## Goal
Remove hard-coded values from the playbook with **variables**, and use **facts** (information Ansible collects about each host) to make output and decisions dynamic.

## Why variables?
In lesson 04, `deploy` appears five times. If the username changes, there are five places to edit. With a variable, the value is defined once.

> iOS comparison: replacing a hard-coded string with a `let` constant or a config value.

## Concepts

### Defining and using variables
```yaml
- name: Example
  hosts: ubuntu
  vars:
    app_user: deploy
    packages:
      - tree
      - htop

  tasks:
    - name: Ensure user exists
      ansible.builtin.user:
        name: "{{ app_user }}"      # {{ }} = insert the value (Jinja2)
```

### The quoting rule (most common beginner error)
If a value **starts** with `{{`, quote the whole value:
```yaml
name: {{ app_user }}          # ❌ YAML reads { as the start of a dictionary
name: "{{ app_user }}"        # ✅
path: /home/{{ app_user }}    # ✅ works, because it starts with "/"
```

### Extra vars
`-e "app_user=builder"` overrides a variable from the command line. Extra vars beat every other place a variable can be defined (later: AWX surveys use the same idea).

### Facts
`TASK [Gathering Facts]` runs the `setup` module and stores what it finds in `ansible_facts`:
```yaml
"{{ ansible_facts['distribution'] }}"              # Ubuntu
"{{ ansible_facts['distribution_version'] }}"      # 26.04
"{{ ansible_facts['memtotal_mb'] }}"               # RAM in MB
"{{ ansible_facts['default_ipv4']['address'] }}"   # main IP (nested value)
```
Explore facts with an ad-hoc command:
```bash
ansible target1 -m ansible.builtin.setup -a "filter=ansible_distribution*"
```

### Two everyday tools
- `inventory_hostname`: the host's name **as written in the inventory** (`target1`, `target2`).
- `ansible.builtin.debug`: prints a message (like `print()`).

## Exercise checklist
- [ ] Explore facts with `setup` and the filters `ansible_distribution*`, `ansible_default_ipv4`, `ansible_mem*`
- [ ] Add `vars:` with `app_user: deploy`, `packages` (list) and `scripts_dir: "/home/{{ app_user }}/scripts"`
- [ ] Replace every hard-coded username, package name and path with a variable
- [ ] Add a first `debug` task that prints: `target1 runs Ubuntu 26.04 with <RAM> MB RAM, IP <ip>` using facts and `inventory_hostname`
- [ ] `--syntax-check`, then run (expect `changed=0`)
- [ ] Predict, then run with `-e "app_user=builder"`
- [ ] Clean up: `ansible all -b -m ansible.builtin.user -a "name=builder state=absent remove=true"`

## Results
_To be filled in after the exercise: debug output, PLAY RECAP of the `-e` run, and my prediction._

## Question
The `default_ipv4` fact shows an IP like `172.17.x.x`, but the inventory connects to `127.0.0.1`. Why are they different, and which one does Ansible use to connect?

_My answer:_

## What I learned
_To be filled in._
