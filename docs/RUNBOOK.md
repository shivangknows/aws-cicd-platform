# Runbook

Real incidents hit while building and deploying this project, and how they were actually diagnosed and fixed — not a hypothetical checklist.

---

## Terraform: security group description rejected

**Symptom:** `terraform apply` failed with:
```
Error: "ingress.1.description" doesn't comply with restrictions
("^[0-9A-Za-z_ .:/()#,@\\[\\]+=&;{}!$*-]*$")
```

**Cause:** An em dash (—) in a security group ingress description. AWS only allows a restricted ASCII character set in these fields — no em dashes, no other typographic punctuation.

**Actual fix:** Replaced the em dash with plain text in `infra/modules/security_group/main.tf`.

---

## Terraform: instance type not free-tier eligible

**Symptom:** `terraform apply` failed creating the EC2 instance:
```
InvalidParameterCombination: The specified instance type is not eligible for Free Tier.
```

**Cause:** `t2.micro` was used, but in `ap-southeast-2` (Sydney) the free-tier-eligible type is `t3.micro`, not `t2.micro`. Free tier instance types vary by region, not just account age.

**Actual fix:** Changed `instance_type` to `t3.micro` in `terraform.tfvars` and re-applied. Terraform only needed to create the one resource that had failed; everything else was already tracked in state.

---

## SSH

**Symptom:** `ssh` hangs indefinitely with no error at all (not "connection refused," not "timed out" — just silence).

**Cause:** Home/mobile IP changed since the security group was last applied. The security group silently drops the connection rather than returning a clear rejection, so SSH just hangs.

**Actual fix:**
```bash
curl ifconfig.me
```
Compared it against `my_ip` in `terraform.tfvars`, updated it, and ran `terraform apply` again — only the security group rule changed, nothing else was touched or recreated.

---

## Jenkins container missing Docker CLI

**Symptom:** Pipeline failed at the Docker build stage:

docker: not found

even though `/var/run/docker.sock` was mounted into the Jenkins container.

**Cause:** Mounting the Docker socket lets the Jenkins container *talk to* the host's Docker daemon, but the `docker` CLI binary itself isn't part of the `jenkins/jenkins:lts` image. The socket and the CLI are two separate things.

**Actual fix:** Installed a static `docker` CLI binary inside the running Jenkins container, and added the `jenkins` user to a group matching the socket's host GID so it had permission to use it:
```bash
docker exec -u root jenkins bash -c '
GID=$(stat -c "%g" /var/run/docker.sock)
curl -fsSL https://download.docker.com/linux/static/stable/x86_64/docker-25.0.3.tgz -o /tmp/docker.tgz
tar -xzf /tmp/docker.tgz -C /usr/local/bin --strip-components=1 docker/docker
groupadd -g $GID dockerhost 2>/dev/null || true
usermod -aG dockerhost jenkins
'
docker restart jenkins
```

---

## Jenkins container exits after installing plugins

**Symptom:** After installing plugins and letting Jenkins "safe restart," the container disappeared entirely from `docker ps` (not even showing as stopped on first glance — needed `docker ps -a` to see it as `Exited`).

**Cause:** Jenkins' own restart mechanism works by exiting the container process entirely and relying on Docker to start it back up. The container was originally run without a restart policy, so nothing brought it back after it exited cleanly.

**Actual fix:**
```bash
docker start jenkins
docker update --restart unless-stopped jenkins
```

---

## Docker build hangs indefinitely at `apt-get install`

**Symptom:** The build sat at the exact same `apt-get install zip` output (debconf frontend fallback messages) for 20+ minutes with zero progress — eventually caused the whole EC2 instance to become unresponsive (SSH started failing with "Connection reset by peer").

**Cause:** `apt-get` attempted to fall back through several interactive-prompt frontends before reaching non-interactive mode, and this fallback chain can hang indefinitely when there's no TTY attached — which is always the case in an automated Jenkins build.

**Actual fix:** Added `ENV DEBIAN_FRONTEND=noninteractive` to the Dockerfile before the `apt-get` step, so apt never attempts interactive prompting in the first place.

---

## Instance unresponsive under memory pressure (no swap)

**Symptom:** SSH failed with `kex_exchange_identification: read: Connection reset by peer` — not a timeout, a reset — while the hung `apt-get` build was consuming resources.

**Cause:** A `t3.micro` has only 1GB RAM and ships with zero swap space by default. Under memory pressure, there's no fallback, and in this case it left even sshd unable to complete its handshake.

**Actual fix:** Rebooted the instance from the AWS Console (Instance state → Reboot — keeps the public IP and EBS volume, unlike stop/start), then added 1GB of swap:
```bash
sudo dd if=/dev/zero of=/swapfile bs=1M count=1024
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
```

---

## Jenkins can't push to ECR: wrong region + missing AWS CLI

**Symptom:**

aws: not found
Error: Cannot perform an interactive login from a non TTY device


**Cause:** Two separate issues stacked together: (1) the Jenkinsfile had a placeholder AWS region (`ap-south-1`, Mumbai) that didn't match where the ECR repo actually was (`ap-southeast-2`, Sydney); (2) the AWS CLI wasn't installed in the Jenkins container, same root cause pattern as the missing Docker CLI.

**Actual fix:** Corrected `AWS_REGION` in the `Jenkinsfile`, and installed AWS CLI v2 inside the Jenkins container:
```bash
docker exec -u root jenkins bash -c '
apt-get update && apt-get install -y --no-install-recommends unzip curl
curl -fsSL "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o /tmp/awscliv2.zip
cd /tmp && unzip -q awscliv2.zip
./aws/install
'
```

---

## Smoke test fails even though the app is actually running

**Symptom:** Deploy stage succeeds, container starts, but the smoke test fails:

curl: (7) Failed to connect to localhost port 8501 after 0 ms


**Cause:** Jenkins itself runs inside its own Docker container. `curl http://localhost:8501` from inside that container refers to Jenkins' own network namespace, not the host's — even though the app container's port mapping is correct on the actual EC2 host. This is a classic "Docker-outside-of-Docker" gotcha: Jenkins talks to the host's Docker daemon via the mounted socket, but it doesn't share the host's network namespace.

**Actual fix:** Ran the health check from inside the app container itself instead, where "localhost" correctly refers to the app:
```groovy
sh """
    sleep 10
    docker exec ${CONTAINER_NAME} python -c "import urllib.request; urllib.request.urlopen('http://localhost:8501/_stcore/health')"
"""
```

---

## App crashes with SyntaxError despite a successful deploy

**Symptom:** Container deployed and the port was reachable, but opening the app in a browser showed:

SyntaxError: unterminated triple-quoted string literal (detected at line 126)


**Cause:** Two separate source files (`streamlit_app.py` and `password_recovery.py`) had corrupted content — a missing opening `"""` for a module docstring in one, and a mangled `importimport itertools` / ` pikepdf` line in the other. Both looked like artifacts from an earlier copy/paste step when the files were first created, not anything to do with the infrastructure.

**Actual fix:** Compared the file actually committed to GitHub (`git show HEAD:<file>`) against what the editor showed, found the corruption was real (not just an unsaved edit), and corrected both files directly, verifying with `git diff` before each commit that the fix had actually been saved to disk.

**Lesson:** This incident also proved the full pipeline was working correctly end-to-end — Jenkins successfully built, pushed, and deployed a broken app exactly as instructed. The error only ever came from the application code itself, not from any part of the infrastructure.

---

## Terraform state lock stuck

**Symptom:** `Error acquiring the state lock... ConditionalCheckFailedException`

This happens if a previous `terraform apply`/`plan` was killed (Ctrl+C, laptop sleep) before it released the DynamoDB lock.

**Fix:** Confirm no other `terraform` process is actually running, then:
```bash
terraform force-unlock <lock-id>
```
(the error message prints the lock ID)