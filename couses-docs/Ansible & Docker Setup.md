# Ansible & Docker Setup

## Complete Hands-on Guide — macOS as Control Node and Docker as Managed Nodes

**Learning Track:** Python → Ansible → Docker → AWX → Ansible Automation Platform

**Environment:** MacBook Pro (macOS), Docker Desktop, Ubuntu Linux Containers, Ansible Core

---

# 1. Introduction

This document explains how to install Ansible and Docker on macOS, create Linux managed nodes using Docker containers, configure SSH authentication, connect the nodes to Ansible, and execute commands remotely.

The objective is to build a small but realistic automation environment that can be used for learning, testing, and understanding real-world Ansible workflows.

By completing this lab, we have established:

- One Ansible Control Node running on macOS.
- Two Ubuntu Managed Nodes running as Docker containers.
- SSH key-based authentication between the control node and managed nodes.
- A dedicated Linux user named `ansible`.
- Passwordless sudo for automation.
- An Ansible inventory containing both managed nodes.
- Successful Ansible connectivity and privilege escalation tests.

# 2. Understanding the Architecture

Before starting the installation, let's understand how the components communicate.

## 2.1 Our lab architecture

We use the following architecture:

**Control Node: MacBook Pro**

The MacBook acts as the Ansible Control Node. It runs Ansible, stores the inventory, and initiates SSH connections to managed nodes.

**Managed Nodes: Docker Containers**

We create two Ubuntu containers using Docker. These containers behave like independent Linux servers for our learning exercises.

| Component                  | Configuration          |
| -------------------------- | ---------------------- |
| Control Node               | MacBook Pro (macOS)    |
| Automation Tool            | Ansible Core           |
| Container Platform         | Docker Desktop         |
| Managed Node 1             | Ubuntu — target1       |
| Managed Node 2             | Ubuntu — target2       |
| SSH User                   | ansible                |
| Target1 Host Port          | 2222                   |
| Target2 Host Port          | 2223                   |
| SSH Port Inside Containers | 22                     |
| Python                     | Python 3               |
| Authentication             | SSH Public/Private Key |

## 2.2 Architecture diagram

```
                  MacBook Pro
              (Ansible Control Node)
                       |
          +------------+------------+
          |                         |
     Ansible Core               Docker Desktop
          |                         |
          |                   Docker Containers
          |                         |
          +------------+------------+
                       |
                 SSH Connections
                       |
             +---------+---------+
             |                   |
        Target1              Target2
        Ubuntu               Ubuntu
        Port 22              Port 22
             |                   |
      Host Port 2222     Host Port 2223
             |                   |
      ansible user        ansible user
             |                   |
        Python 3              Python 3
             |                   |
         sudo/root            sudo/root
```

## 2.3 Understanding the connection

Ansible connects to managed nodes using SSH.

The connection flow is:

1. We execute an Ansible command on the MacBook.
2. Ansible reads the inventory file.
3. It identifies the target managed nodes.
4. It connects to the nodes using SSH.
5. SSH authenticates using the private key stored on the Mac.
6. Ansible executes the required module on the remote node.
7. The node returns the execution result.

For Target1:

```
MacBook: 127.0.0.1:2222
             |
             | Docker port forwarding
             |
Container: target1:22
```

For Target2:

```
MacBook: 127.0.0.1:2223
             |
             | Docker port forwarding
             |
Container: target2:22
```

**Important:** Both containers use port 22 internally. We use different host ports (2222 and 2223) so that the Mac can distinguish between them.

# 3. Prerequisites

Before starting, ensure the following are available:

- MacBook Pro running macOS.
- Terminal application.
- Docker Desktop.
- Python 3.
- Ansible Core.
- Visual Studio Code or another text editor.
- Internet connectivity for downloading packages.
- Basic understanding of terminal commands.

We use a Python virtual environment to keep Ansible dependencies isolated from the system Python installation.

# 4. Install Docker on macOS

## 4.1 What is Docker?

Docker is a platform used to package and run applications in containers.

A container provides an isolated environment with its own filesystem, processes, and networking.

For our lab, Docker allows us to run two Ubuntu Linux environments without installing two separate virtual machines.

## 4.2 Install Docker Desktop

1. Visit the official Docker website:

   [https://www.docker.com/products/docker-desktop/](https://www.docker.com/products/docker-desktop/)

2. Download Docker Desktop for Mac.
3. Select the correct version for your Mac:
   - Apple Silicon
   - Intel Chip
4. Install Docker Desktop.
5. Start Docker Desktop.

Wait until Docker Desktop reports that Docker is running.

## 4.3 Verify Docker installation

Open Terminal and execute:

```
docker --version
```

This displays the installed Docker version.

Check Docker Compose:

```
docker compose version
```

Check whether Docker is running:

```
docker info
```

If Docker is working, these commands should return Docker information without connection errors.

## 4.4 Understand important Docker commands

| Command                        | Purpose                            |
| ------------------------------ | ---------------------------------- |
| `docker --version`             | Displays Docker version            |
| `docker info`                  | Displays Docker engine information |
| `docker images`                | Lists downloaded images            |
| `docker ps`                    | Lists running containers           |
| `docker ps -a`                 | Lists all containers               |
| `docker pull ubuntu:latest`    | Downloads Ubuntu image             |
| `docker logs target1`          | Displays container logs            |
| `docker exec -it target1 bash` | Opens a shell inside Target1       |
| `docker stop target1`          | Stops Target1                      |
| `docker start target1`         | Starts Target1                     |
| `docker rm target1`            | Removes Target1                    |

# 5. Install Python and Ansible on macOS

## 5.1 Why do we need Python?

Ansible is primarily written in Python.

Python is required on the control node to run Ansible. Most Ansible modules also require Python on the managed Linux nodes.

## 5.2 Check Python installation

Run:

```
python3 --version
```

If Python is not installed, install it using the official Python installer or Homebrew.

Homebrew installation instructions:

[https://brew.sh/](https://brew.sh/)

Then:

```
brew install python
```

Verify:

```
python3 --version
```

## 5.3 Create a project directory

We created our lab inside:

```
~/Documents/Work/Ansible/Session1_PingPong
```

Navigate to the project directory:

```
cd ~/Documents/Work/Ansible/Session1_PingPong
```

If the directory does not exist:

```
mkdir -p ~/Documents/Work/Ansible/Session1_PingPong

cd ~/Documents/Work/Ansible/Session1_PingPong
```

## 5.4 Create a Python virtual environment

A virtual environment isolates Python packages for a particular project.

Create it:

```
python3 -m venv .venv
```

Activate it:

```
source .venv/bin/activate
```

After activation, the terminal prompt displays:

```
(.venv)
```

This indicates that the virtual environment is active.

## 5.5 Install Ansible

Upgrade pip:

```
python -m pip install --upgrade pip
```

Install Ansible Core:

```
python -m pip install ansible-core
```

Verify installation:

```
ansible --version
```

Also check:

```
ansible-inventory --version
```

Our lab previously used Ansible Core 2.21.5. The installed version can be checked using the command above.

**Important:** Always activate the virtual environment before using Ansible commands in this project.

To activate it again later:

```
cd ~/Documents/Work/Ansible/Session1_PingPong

source .venv/bin/activate
```

# 6. Download the Ubuntu Docker Image

## 6.1 What is a Docker Image?

A Docker image is a read-only template used to create containers.

Think of an image as a blueprint and a container as an actual running instance created from that blueprint.

We use the Ubuntu image to create our managed nodes.

Download Ubuntu:

```
docker pull ubuntu:latest
```

Verify the downloaded image:

```
docker images
```

Our lab used:

```
ubuntu:latest
```

The actual Ubuntu version observed inside our containers was Ubuntu 26.04.1 LTS.

**Best practice:** For repeatable production or shared lab environments, prefer a specific image version rather than relying on the moving `latest` tag.

# 7. Create Two Ubuntu Managed Nodes

We now create two Docker containers.

## 7.1 Create Target1

Run on the Mac terminal:

```
docker run -d \
  --name target1 \
  -p 127.0.0.1:2222:22 \
  ubuntu:latest \
  sleep infinity
```

Explanation:

| Parameter           | Meaning                                 |
| ------------------- | --------------------------------------- |
| `docker run`        | Creates and starts a container          |
| `-d`                | Runs the container in detached mode     |
| `--name target1`    | Assigns the container name              |
| `-p`                | Publishes a container port to the host  |
| `127.0.0.1:2222:22` | Maps Mac port 2222 to container port 22 |
| `ubuntu:latest`     | Uses the Ubuntu image                   |
| `sleep infinity`    | Keeps the container running             |

## 7.2 Create Target2

```
docker run -d \
  --name target2 \
  -p 127.0.0.1:2223:22 \
  ubuntu:latest \
  sleep infinity
```

The only important difference is the container name and host port.

- Target1 uses host port 2222.
- Target2 uses host port 2223.

Both containers listen for SSH connections on port 22 internally.

## 7.3 Verify containers

Run:

```
docker ps
```

Expected structure:

```
CONTAINER ID   IMAGE          COMMAND
540bbd2e9440   ubuntu:latest  sleep infinity
9fb87e0b7546   ubuntu:latest  sleep infinity
```

Container names:

```
target1
target2
```

# 8. Configure Target1

We need to install SSH and Python inside the Ubuntu container.

## 8.1 Enter Target1

From the Mac terminal:

```
docker exec -it target1 bash
```

Explanation:

- `docker exec` executes a command inside an existing container.
- `-i` keeps standard input open.
- `-t` allocates a terminal.
- `target1` identifies the container.
- `bash` opens its shell.

You should see a root prompt similar to:

```
root@9fb87e0b7546:/#
```

## 8.2 Update Ubuntu packages

Inside Target1:

```
apt update
```

This refreshes the package repository information.

## 8.3 Install required packages

```
apt install -y openssh-server python3 sudo
```

Explanation:

| Package          | Purpose                                         |
| ---------------- | ----------------------------------------------- |
| `openssh-server` | Allows incoming SSH connections                 |
| `python3`        | Required by Ansible modules                     |
| `sudo`           | Allows users to execute administrative commands |

## 8.4 Start SSH

```
service ssh start
```

Verify:

```
service ssh status
```

Expected:

```
* sshd is running
```

## 8.5 Verify Python

```
python3 --version
```

Our container reported:

```
Python 3.14.4
```

## 8.6 Verify SSH daemon

```
which sshd
```

Expected:

```
/usr/sbin/sshd
```

Remember:

- `ssh` is the SSH client.
- `sshd` is the SSH server daemon.

## 8.7 Verify SSH listening port

```
ss -tlnp
```

Expected:

```
LISTEN  0  128  0.0.0.0:22  0.0.0.0:*
LISTEN  0  128  [::]:22     [::]:*
```

This confirms that SSH is listening on port 22 inside the container.

If the `ss` command is unavailable:

```
apt install -y iproute2
```

# 9. Create the Ansible User on Target1

Instead of connecting as root, we create a dedicated user named `ansible`.

This follows a better operational practice.

## 9.1 Create the user

Inside Target1:

```
useradd -m -s /bin/bash ansible
```

Explanation:

| Parameter      | Purpose                      |
| -------------- | ---------------------------- |
| `useradd`      | Creates a Linux user         |
| `-m`           | Creates the home directory   |
| `-s /bin/bash` | Sets Bash as the login shell |
| `ansible`      | Username                     |

The home directory is:

```
/home/ansible
```

## 9.2 Configure passwordless sudo

Run:

```
echo "ansible ALL=(ALL) NOPASSWD:ALL" > /etc/sudoers.d/ansible
```

Set the correct permissions:

```
chmod 440 /etc/sudoers.d/ansible
```

Validate the configuration:

```
visudo -cf /etc/sudoers.d/ansible
```

Expected:

```
/etc/sudoers.d/ansible: parsed OK
```

The configuration means:

- `ansible` is the username.
- `ALL` means the rule applies on all hosts.
- `(ALL)` means commands may run as any user.
- `NOPASSWD` means sudo does not request a password.

**Security note:** Passwordless sudo is acceptable for this isolated learning lab. Production environments should use least privilege and carefully controlled privilege escalation.

# 10. Configure SSH Key-Based Authentication

This is one of the most important steps.

Instead of entering a password every time Ansible connects to a managed node, we use SSH key-based authentication.

## 10.1 Understand public and private keys

SSH authentication uses two related keys:

**Private Key**

- Stays on the MacBook.
- Must be kept secret.
- Used to prove the client's identity.

Our private key:

```
~/.ssh/ansible_lab_ed25519
```

**Public Key**

- Can be copied to managed nodes.
- Stored in the user's `authorized_keys` file.
- Used by the SSH server to verify authentication.

Our public key:

```
~/.ssh/ansible_lab_ed25519.pub
```

The private key must never be copied into the managed containers.

## 10.2 Verify the SSH key pair

On the Mac:

```
ls -l ~/.ssh/ansible_lab_ed25519*
```

Expected files:

```
ansible_lab_ed25519
ansible_lab_ed25519.pub
```

Recommended permissions:

```
Private key: 600
Public key:  644
```

## 10.3 Copy the public key to Target1

First exit Target1:

```
exit
```

Now run on the Mac:

```
docker exec -i target1 bash -c 'mkdir -p /home/ansible/.ssh && cat > /home/ansible/.ssh/authorized_keys' < ~/.ssh/ansible_lab_ed25519.pub
```

This command:

1. Creates the `.ssh` directory.
2. Reads the public key from the Mac.
3. Writes it into `authorized_keys` inside Target1.

## 10.4 Set correct ownership and permissions

```
docker exec target1 bash -c 'chown -R ansible:ansible /home/ansible/.ssh && chmod 700 /home/ansible/.ssh && chmod 600 /home/ansible/.ssh/authorized_keys'
```

Explanation:

| Permission | Meaning                                              |
| ---------- | ---------------------------------------------------- |
| `700`      | Only the owner can access the `.ssh` directory       |
| `600`      | Only the owner can read and modify `authorized_keys` |

Verify:

```
docker exec target1 ls -la /home/ansible/.ssh/
```

Expected:

```
drwx------ 2 ansible ansible ... .
-rw------- 1 ansible ansible ... authorized_keys
```

# 11. Connect to Target1 Using SSH

From the Mac terminal:

```
ssh -i ~/.ssh/ansible_lab_ed25519 -p 2222 ansible@127.0.0.1
```

Explanation:

| Parameter   | Purpose                     |
| ----------- | --------------------------- |
| `ssh`       | Starts an SSH connection    |
| `-i`        | Specifies the private key   |
| `-p 2222`   | Specifies the host SSH port |
| `ansible`   | Remote username             |
| `127.0.0.1` | Mac localhost               |

On the first connection, SSH may ask:

```
Are you sure you want to continue connecting (yes/no)?
```

Before accepting, verify the host fingerprint through a trusted channel.

For example, on the Mac:

```
docker exec target1 ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub
```

Compare this fingerprint with the one shown by the SSH client. If they match, type:

```
yes
```

A successful connection looks similar to:

```
ansible@9fb87e0b7546:~$
```

## 11.1 Verify Target1

Inside the SSH session:

```
whoami
```

Expected:

```
ansible
```

Check hostname:

```
hostname
```

Check Python:

```
python3 --version
```

Test passwordless sudo:

```
sudo -n whoami
```

Expected:

```
root
```

The `-n` option tells sudo not to prompt for a password.

This confirms that the `ansible` user can execute administrative commands without an interactive password prompt.

# 12. Configure Target2

We repeat the same configuration for the second Ubuntu container.

## 12.1 Enter Target2

Exit Target1 if you are still connected:

```
exit
```

Enter Target2:

```
docker exec -it target2 bash
```

## 12.2 Update packages

```
apt update
```

## 12.3 Install packages

```
apt install -y openssh-server python3 sudo
```

## 12.4 Start SSH

```
service ssh start
```

Verify:

```
service ssh status
```

## 12.5 Verify installation

```
python3 --version
which sshd
ss -tlnp
```

Expected:

- Python 3 installed.
- SSH daemon available at `/usr/sbin/sshd`.
- SSH listening on port 22.

## 12.6 Create the Ansible user

```
useradd -m -s /bin/bash ansible
```

## 12.7 Configure passwordless sudo

```
echo "ansible ALL=(ALL) NOPASSWD:ALL" > /etc/sudoers.d/ansible

chmod 440 /etc/sudoers.d/ansible

visudo -cf /etc/sudoers.d/ansible
```

Expected:

```
/etc/sudoers.d/ansible: parsed OK
```

## 12.8 Exit Target2

```
exit
```

# 13. Configure SSH Key Authentication for Target2

From the Mac terminal, copy the same public key.

```
docker exec -i target2 bash -c 'mkdir -p /home/ansible/.ssh && cat > /home/ansible/.ssh/authorized_keys' < ~/.ssh/ansible_lab_ed25519.pub
```

Set ownership and permissions:

```
docker exec target2 bash -c 'chown -R ansible:ansible /home/ansible/.ssh && chmod 700 /home/ansible/.ssh && chmod 600 /home/ansible/.ssh/authorized_keys'
```

Verify:

```
docker exec target2 ls -la /home/ansible/.ssh/
```

# 14. Connect to Target2 Using SSH

Run on the Mac:

```
ssh -i ~/.ssh/ansible_lab_ed25519 -p 2223 ansible@127.0.0.1
```

Verify the host fingerprint before accepting a new host identity:

```
docker exec target2 ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub
```

After successful connection, run:

```
whoami

hostname

python3 --version

sudo -n whoami
```

Expected:

```
ansible
540bbd2e9440
Python 3.14.4
root
```

Both nodes are now configured.

# 15. Understanding SSH Host Identification

During our setup, we encountered:

```
WARNING: REMOTE HOST IDENTIFICATION HAS CHANGED!
```

This happened because the Docker containers had been recreated, generating new SSH host keys.

The Mac still remembered the previous host identity in:

```
~/.ssh/known_hosts
```

SSH detected that the identity had changed and refused the connection.

For our recreated local lab container, after verifying its new fingerprint, we removed the old entry:

```
ssh-keygen -R '[127.0.0.1]:2222'
```

For Target2, the equivalent command is:

```
ssh-keygen -R '[127.0.0.1]:2223'
```

Then reconnect:

```
ssh -i ~/.ssh/ansible_lab_ed25519 -p 2222 ansible@127.0.0.1
```

**Important:** Do not blindly remove or accept changed SSH host keys on production systems. A changed fingerprint can indicate a legitimate rebuild, but it can also indicate a man-in-the-middle attack. Always investigate and verify first.

# 16. Create the Ansible Inventory

Now that both nodes are accessible through SSH, we configure Ansible to manage them.

## 16.1 What is Ansible Inventory?

Inventory is the list of managed hosts that Ansible can automate.

It contains information such as:

- Hostnames.
- IP addresses.
- SSH ports.
- SSH usernames.
- Private key locations.
- Python interpreter paths.
- Privilege escalation settings.

Think of inventory as an address book for Ansible.

## 16.2 Create the inventory directory

From the project root on the Mac:

```
mkdir -p inventory
```

## 16.3 Create the inventory file

```
touch inventory/hosts.ini
```

Open the file using VS Code:

```
code inventory/hosts.ini
```

## 16.4 Add inventory configuration

```
[ubuntu]
target1 ansible_host=127.0.0.1 ansible_port=2222
target2 ansible_host=127.0.0.1 ansible_port=2223

[ubuntu:vars]
ansible_user=ansible
ansible_ssh_private_key_file=/Users/<mac-username>/.ssh/ansible_lab_ed25519
ansible_python_interpreter=/usr/bin/python3
ansible_become=true
ansible_become_method=sudo
```

Replace `<mac-username>` with the actual macOS username.

For our environment, the path was:

```
ansible_ssh_private_key_file=~/.ssh/ansible_lab_ed25519
```

## 16.5 Understand the inventory

### Group definition

```
[ubuntu]
```

This creates a group called `ubuntu`.

Both containers belong to this group.

### Target1

```
target1 ansible_host=127.0.0.1 ansible_port=2222
```

Ansible connects to localhost using port 2222.

### Target2

```
target2 ansible_host=127.0.0.1 ansible_port=2223
```

Ansible connects to localhost using port 2223.

### Group variables

```
[ubuntu:vars]
```

These variables apply to every host in the `ubuntu` group.

| Variable                       | Purpose                            |
| ------------------------------ | ---------------------------------- |
| `ansible_user`                 | Linux user used for SSH            |
| `ansible_ssh_private_key_file` | Location of the private SSH key    |
| `ansible_python_interpreter`   | Python executable on managed nodes |
| `ansible_become`               | Enables privilege escalation       |
| `ansible_become_method`        | Uses sudo for privilege escalation |

The benefit of group variables is that we do not need to repeat the same configuration for every host.

# 17. Verify Ansible Inventory

Run on the Mac:

```
ansible-inventory -i inventory/hosts.ini --graph
```

Expected:

```
@all:
  |--@ungrouped:
  |--@ubuntu:
  |  |--target1
  |  |--target2
```

This confirms that Ansible has successfully read the inventory.

The `--graph` option displays hosts and their group hierarchy.

# 18. Execute Your First Ansible Ping Test

This is the first real Ansible automation test.

Run:

```
ansible all -i inventory/hosts.ini -m ansible.builtin.ping
```

Expected:

```
target1 | SUCCESS => {
    "changed": false,
    "ping": "pong"
}

target2 | SUCCESS => {
    "changed": false,
    "ping": "pong"
}
```

## 18.1 Understand the command

| Parameter              | Meaning                                   |
| ---------------------- | ----------------------------------------- |
| `ansible`              | Runs the Ansible ad-hoc command interface |
| `all`                  | Targets all hosts in inventory            |
| `-i`                   | Specifies the inventory file              |
| `-m`                   | Specifies the module                      |
| `ansible.builtin.ping` | Executes Ansible's ping module            |

## 18.2 What does ping pong mean?

Ansible's ping module is different from the traditional Linux network ping command.

It checks whether Ansible can:

1. Connect to the managed node through SSH.
2. Authenticate successfully.
3. Execute the remote Python-based module.
4. Receive the expected response.

If the result is `pong`, connectivity and module execution have succeeded.

`changed: false` means the test did not change the managed node's configuration.

# 19. Test Ansible Privilege Escalation

We have confirmed that Ansible can connect to both nodes.

Now we test whether it can execute commands with root privileges.

Run:

```
ansible all -i inventory/hosts.ini -b -m ansible.builtin.command -a "whoami"
```

Expected:

```
target1 | CHANGED | rc=0 >>
root

target2 | CHANGED | rc=0 >>
root
```

## 19.1 Understand the command

| Parameter                 | Purpose                               |
| ------------------------- | ------------------------------------- |
| `all`                     | Targets all managed nodes             |
| `-i`                      | Specifies the inventory               |
| `-b`                      | Enables privilege escalation          |
| `-m`                      | Specifies the module                  |
| `ansible.builtin.command` | Executes a command on the remote node |
| `-a`                      | Supplies module arguments             |
| `whoami`                  | Displays the current Linux user       |

Why does the output show `root`?

Our SSH connection uses:

```
ansible
```

But the `-b` option tells Ansible to use sudo before executing the command.

Therefore, the command executes as:

```
root
```

This confirms that privilege escalation works correctly.

The `CHANGED` status here is expected: the command module reports that it executed a command, even though `whoami` itself does not modify the system.

# 20. Useful Ansible Commands for Daily Practice

Once connectivity is working, we can start using Ansible to perform Linux administration tasks.

## 20.1 Check Ansible version

```
ansible --version
```

## 20.2 Check all managed nodes

```
ansible all -i inventory/hosts.ini -m ansible.builtin.ping
```

## 20.3 Target only Target1

```
ansible target1 -i inventory/hosts.ini -m ansible.builtin.ping
```

## 20.4 Target only Target2

```
ansible target2 -i inventory/hosts.ini -m ansible.builtin.ping
```

## 20.5 Target the Ubuntu group

```
ansible ubuntu -i inventory/hosts.ini -m ansible.builtin.ping
```

## 20.6 Check hostname

```
ansible all -i inventory/hosts.ini -m ansible.builtin.command -a "hostname"
```

## 20.7 Check uptime

```
ansible all -i inventory/hosts.ini -m ansible.builtin.command -a "uptime"
```

## 20.8 Check disk usage

```
ansible all -i inventory/hosts.ini -m ansible.builtin.command -a "df -h"
```

## 20.9 Check memory

```
ansible all -i inventory/hosts.ini -m ansible.builtin.command -a "free -h"
```

## 20.10 Check operating system

```
ansible all -i inventory/hosts.ini -m ansible.builtin.command -a "cat /etc/os-release"
```

These are examples of Ansible ad-hoc commands.

An ad-hoc command is useful for a quick, one-time task without creating a playbook.

# 21. Understanding Important Ansible Concepts

Let's summarize the concepts introduced in this lab.

| Concept            | Explanation                                                     |
| ------------------ | --------------------------------------------------------------- |
| Control Node       | Machine where Ansible is installed and executed                 |
| Managed Node       | Remote machine controlled by Ansible                            |
| Inventory          | List of managed nodes                                           |
| Host Group         | Logical grouping of managed nodes                               |
| SSH                | Protocol used for remote connections                            |
| SSH Public Key     | Key copied to managed nodes                                     |
| SSH Private Key    | Secret key retained on the control node                         |
| SSH Daemon         | Service accepting incoming SSH connections                      |
| Python Interpreter | Python executable used by remote modules                        |
| Module             | Reusable unit of Ansible functionality                          |
| Ad-hoc Command     | One-time Ansible instruction                                    |
| Playbook           | YAML file containing one or more automation tasks               |
| Become             | Ansible privilege escalation mechanism                          |
| Sudo               | Linux command used to execute commands with elevated privileges |

# 22. Troubleshooting Common Problems

## Problem 1: Docker is not running

Error:

```
Cannot connect to the Docker daemon
```

Solution:

- Start Docker Desktop.
- Wait until Docker reports that it is running.
- Execute:

```
docker info
```

## Problem 2: SSH connection refused

Error:

```
Connection refused
```

Possible reasons:

- Container is stopped.
- SSH server is not installed.
- SSH service is not running.
- Docker port mapping is incorrect.

Check:

```
docker ps
```

Check SSH service inside the container:

```
service ssh status
```

Check port 22:

```
ss -tlnp
```

## Problem 3: Permission denied (publickey)

Error:

```
Permission denied (publickey)
```

Possible reasons:

- Public key was not copied correctly.
- Incorrect file ownership.
- Incorrect permissions.
- Wrong private key.
- Wrong username.

Verify:

```
docker exec target1 ls -la /home/ansible/.ssh/
```

Correct permissions:

```
docker exec target1 bash -c 'chown -R ansible:ansible /home/ansible/.ssh && chmod 700 /home/ansible/.ssh && chmod 600 /home/ansible/.ssh/authorized_keys'
```

## Problem 4: SSH host identification changed

Error:

```
WARNING: REMOTE HOST IDENTIFICATION HAS CHANGED!
```

Verify the new host fingerprint first.

For the local lab, after confirming the container was legitimately recreated:

```
ssh-keygen -R '[127.0.0.1]:2222'
```

Then reconnect.

## Problem 5: Ansible cannot find Python

Error:

```
The module interpreter was not found
```

Verify Python inside the managed node:

```
python3 --version
```

Verify its path:

```
which python3
```

Our inventory specifies:

```
ansible_python_interpreter=/usr/bin/python3
```

## Problem 6: Ansible cannot find the inventory

Check the file:

```
ls -l inventory/hosts.ini
```

Check the inventory:

```
ansible-inventory -i inventory/hosts.ini --graph
```

Ensure you execute commands from the project root or provide the correct absolute path.

# 23. Docker Container Management

These commands are useful when restarting or managing your lab.

## List running containers

```
docker ps
```

## List all containers

```
docker ps -a
```

## Stop both containers

```
docker stop target1 target2
```

## Start both containers

```
docker start target1 target2
```

## Enter Target1

```
docker exec -it target1 bash
```

## Enter Target2

```
docker exec -it target2 bash
```

## View container logs

```
docker logs target1
```

```
docker logs target2
```

**Important:** Stopping and starting a container preserves its writable filesystem. Removing and recreating a container does not preserve its internal configuration unless that configuration is stored in persistent volumes or rebuilt automatically.

Our current lab configuration is inside the containers. Avoid removing them unless you intend to rebuild the nodes.

# 24. Current Project Structure

Our project can be organized as follows:

```
Session1_PingPong/
│
├── .venv/
│   └── Python virtual environment
│
└── inventory/
    └── hosts.ini
```

As we continue learning, we will expand this structure:

```
Session1_PingPong/
│
├── .venv/
│
├── inventory/
│   ├── hosts.ini
│   └── group_vars/
│       └── ubuntu.yml
│
├── playbooks/
│   ├── ping.yml
│   ├── system_info.yml
│   └── install_packages.yml
│
├── roles/
│
├── templates/
│
└── README.md
```

We will introduce these directories gradually as we learn playbooks, variables, templates, and roles.

# 25. Interview Preparation

Here are some questions you should be able to answer after completing this lab.

### Q1. What is Ansible?

Ansible is an open-source automation tool used for configuration management, application deployment, infrastructure provisioning, and IT automation.

It uses a control node to communicate with managed nodes, commonly through SSH.

### Q2. What is the difference between an Ansible Control Node and a Managed Node?

The Control Node is where Ansible is installed and where automation commands are executed.

Managed Nodes are the remote machines that Ansible manages.

In our lab, the MacBook is the Control Node, and the two Ubuntu containers are Managed Nodes.

### Q3. Why did we use Docker?

Docker provides lightweight, isolated Linux environments.

We used Docker to simulate multiple Linux servers on one MacBook without creating separate virtual machines.

### Q4. Why do we need SSH?

SSH provides secure remote communication between the Ansible Control Node and managed Linux nodes.

Ansible uses SSH to authenticate and execute tasks remotely.

### Q5. Why did we use SSH key-based authentication?

It avoids repeatedly entering passwords and provides a secure authentication mechanism.

The private key stays on the Control Node, while the corresponding public key is placed in the managed node's `authorized_keys` file.

### Q6. Why did we create an ansible user?

Using a dedicated automation account is better than connecting directly as root.

It also allows us to control which privileges Ansible can use.

### Q7. Why do we need Python on managed nodes?

Most Ansible modules use Python to perform operations on managed Linux nodes.

Therefore, the required Python interpreter must be available on the managed nodes.

### Q8. What is an Ansible Inventory?

Inventory defines the hosts and groups that Ansible manages.

It can also contain connection details, usernames, SSH keys, and other host-specific or group-specific variables.

### Q9. What is the difference between a module and a playbook?

A module performs a particular operation, such as checking connectivity or managing a package.

A playbook is a YAML file that defines an organized sequence of automation tasks, often using multiple modules.

### Q10. What is privilege escalation in Ansible?

Privilege escalation allows Ansible to execute tasks with elevated permissions.

We used:

```
-b
```

This enables Ansible's become mechanism, which used sudo in our lab.

### Q11. What is an Ansible ad-hoc command?

It is a one-time command executed against one or more managed nodes without creating a playbook.

Example:

```
ansible all -i inventory/hosts.ini -m ansible.builtin.ping
```

### Q12. Is Ansible agentless?

Ansible is generally described as agentless for Linux SSH-based management.

We did not install a continuously running Ansible agent on either Ubuntu container. Ansible connected over SSH and executed its modules remotely.

The managed nodes still require SSH access and suitable Python support for most modules.

### Q13. What is the difference between Docker and a virtual machine?

A virtual machine generally runs a complete guest operating system on virtualized hardware.

A Docker container shares the host operating system's kernel while providing isolated processes and filesystem environments.

Containers are generally lighter than full virtual machines.

### Q14. Why did we map ports 2222 and 2223?

Both containers listen on SSH port 22 internally.

Since the Mac needs to access both containers through localhost, we mapped different host ports:

- 2222 → Target1 port 22.
- 2223 → Target2 port 22.

### Q15. Does Ansible's ping module use ICMP?

No. The Ansible ping module checks whether Ansible can establish its connection, execute its module on the managed node, and receive a response. It is not the same as the operating system's ICMP ping command.

# 26. Recommended Next Learning Steps

Now that the infrastructure is ready, the next learning stages are:

| Priority | Topic                       | What to learn                                       |
| -------- | --------------------------- | --------------------------------------------------- |
| 1        | Linux fundamentals          | Filesystem, users, permissions, processes, services |
| 2        | Ansible ad-hoc commands     | Execute one-time commands on multiple servers       |
| 3        | Ansible modules             | command, shell, copy, file, apt, service            |
| 4        | YAML fundamentals           | Syntax, lists, dictionaries, indentation            |
| 5        | Ansible Playbooks           | Automate repeatable tasks                           |
| 6        | Variables and facts         | Dynamic and reusable configuration                  |
| 7        | Conditions and loops        | Build flexible automation                           |
| 8        | Handlers and templates      | Event-driven automation and configuration files     |
| 9        | Roles                       | Organize reusable automation                        |
| 10       | Ansible Vault               | Protect passwords and secrets                       |
| 11       | Docker                      | Images, containers, networks, volumes               |
| 12       | AWX                         | Web-based Ansible automation                        |
| 13       | Ansible Automation Platform | Enterprise automation architecture                  |

---

# 27. Final Lab Summary

We successfully created a two-node Ansible environment using Docker on macOS.

**What we achieved:**

1. Installed Docker Desktop.
2. Installed Python and Ansible Core.
3. Created and activated a Python virtual environment.
4. Downloaded the Ubuntu Docker image.
5. Created two Ubuntu containers.
6. Installed OpenSSH Server, Python, and sudo.
7. Created the dedicated `ansible` Linux user.
8. Configured passwordless sudo.
9. Configured SSH public-key authentication.
10. Connected to both nodes manually using SSH.
11. Created an Ansible inventory.
12. Verified the inventory structure.
13. Executed the Ansible ping module successfully.
14. Verified privilege escalation using sudo.

**Final result:**

```
Control Node: MacBook Pro

Managed Nodes:

Target1
Ubuntu
SSH: 127.0.0.1:2222
User: ansible
Status: SUCCESS

Target2
Ubuntu
SSH: 127.0.0.1:2223
User: ansible
Status: SUCCESS
```

Both managed nodes successfully returned:

```
ping: pong
```

And the privilege escalation test returned:

```
root
```

**Congratulations! Your first two-node Ansible lab is successfully configured.**

Keep this document as your lab reference. The best way to become confident with Ansible is to rebuild the environment yourself, understand every command, and gradually automate more real-world Linux administration tasks.
