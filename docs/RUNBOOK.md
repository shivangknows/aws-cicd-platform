# Runbook

This is the single most important file in the repo for interviews. Fill in the "Actual fix" lines as you hit each issue for real — a runbook written in advance of actually breaking anything is just a checklist; a runbook with real fixes in it is evidence you built and operated the thing yourself.

---

## SSH

**Symptom:** `ssh: connect to host <ip> port 22: Connection timed out`

Checklist:
1. Is the security group rule for port 22 scoped to your *current* IP? Home/mobile IPs change — re-check with `curl ifconfig.me` and compare to what's in `terraform.tfvars`, then `terraform apply` again if it drifted.
2. Is the instance actually running? `aws ec2 describe-instances --instance-ids <id> --query 'Reservations[].Instances[].State'`
3. Right key file, right permissions? `chmod 400 <key>.pem` — SSH silently rejects keys with overly permissive modes.
4. Right username for the AMI — Amazon Linux uses `ec2-user`, Ubuntu uses `ubuntu`.

**Actual fix (fill in):** _…_

---

## Jenkins can't push to ECR

**Symptom:** `no basic auth credentials` or `denied: User is not authorized to perform ecr:...`

Checklist:
1. Is the EC2 instance profile actually attached? `aws ec2 describe-instances --instance-ids <id> --query 'Reservations[].Instances[].IamInstanceProfile'`
2. Does the role have `AmazonEC2ContainerRegistryPowerUser` attached? (It should — the `ec2` Terraform module attaches it.)
3. Is the Jenkins container able to reach the EC2 instance metadata service? If Jenkins runs with a custom Docker network, IMDS access can get blocked — the default bridge network usually works, but check `docker network inspect`.
4. Did the ECR login actually run before `docker push`? Pipeline stage order matters — see `Jenkinsfile`'s `Push to ECR` stage.

**Actual fix (fill in):** _…_

---

## Container fails CloudWatch / Jenkins health check

**Symptom:** Deploy stage's smoke test fails on `curl .../_stcore/health`

Checklist:
1. Is Streamlit actually listening on `0.0.0.0`, not `127.0.0.1`? (The Dockerfile sets `--server.address=0.0.0.0` — if you edited it, check this first.)
2. Give it more than 10 seconds — Streamlit's first boot (installing/importing dependencies) can be slower on a `t2.micro`'s limited CPU credits than on your laptop.
3. `docker logs <container>` for the actual Python traceback — a missing file (e.g. `wordlist.txt` not copied into the image) will crash the app silently from the outside.

**Actual fix (fill in):** _…_

---

## Networking / "it works on my machine but not on EC2"

**Symptom:** App loads locally via `docker run` but times out at `http://<ec2-ip>:8501`

Checklist:
1. Security group allows 8501 inbound? (It should by default in this repo — check it wasn't narrowed.)
2. Is the container actually bound to the host's 8501? `docker ps` — check the `PORTS` column.
3. Is anything else already listening on 8501 on the host? `sudo ss -tulpn | grep 8501`

**Actual fix (fill in):** _…_

---

## CloudWatch alarm never fires / stays in INSUFFICIENT_DATA

**Symptom:** Memory/disk alarms stuck in grey "insufficient data" state

Checklist:
1. Is the CloudWatch agent actually running? `sudo /opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl -a status`
2. Does the agent config's metric names match the alarm's `metric_name` exactly (`mem_used_percent`, `disk_used_percent`) — these are case-sensitive and a common copy-paste mistake.
3. Disk alarm dimensions (`device`, `fstype`, `path`) must match what the agent actually reports for your instance — run `df -hT /` on the host and compare; a `t2.micro` with a different AMI/storage layout than expected is a common mismatch.

**Actual fix (fill in):** _…_

---

## Terraform state lock stuck

**Symptom:** `Error acquiring the state lock... ConditionalCheckFailedException`

This happens if a previous `terraform apply`/`plan` was killed (Ctrl+C, laptop sleep) before it released the DynamoDB lock.

1. Confirm no other `terraform` process is actually running.
2. `terraform force-unlock <lock-id>` (the error message prints the lock ID).

**Actual fix (fill in):** _…_
