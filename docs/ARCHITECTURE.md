# Architecture

```
                         ┌─────────────────────┐
                         │   Developer laptop   │
                         │  (git push)          │
                         └──────────┬───────────┘
                                    │
                                    ▼
                         ┌─────────────────────┐
                         │       GitHub         │
                         │  (webhook on push)   │
                         └──────────┬───────────┘
                                    │ webhook
                                    ▼
┌───────────────────────────────────────────────────────────────────┐
│ AWS — VPC (10.0.0.0/16), single public subnet, one AZ              │
│                                                                     │
│   ┌───────────────────────────────────────────────────────────┐   │
│   │ EC2 instance (t2.micro)              IAM instance profile  │   │
│   │                                       (ECR pull/push,      │   │
│   │  ┌──────────────┐   docker.sock       CloudWatch metrics — │   │
│   │  │ Jenkins       │◄──────────────┐    no static AWS keys)  │   │
│   │  │ (container)   │               │                         │   │
│   │  │ 1. checkout   │               │                         │   │
│   │  │ 2. build image│               │                         │   │
│   │  │ 3. push → ECR │──────┐        │                         │   │
│   │  │ 4. deploy     │      │        │                         │   │
│   │  └──────────────┘      │        │                         │   │
│   │                         │        ▼                         │   │
│   │  ┌──────────────┐      │  ┌──────────────┐                 │   │
│   │  │ CloudWatch    │      │  │ App container │                │   │
│   │  │ agent         │      │  │ (Streamlit,   │◄── port 8501  │   │
│   │  │ (mem/disk)    │      │  │  port 8501)   │                │   │
│   │  └──────┬───────┘      │  └──────────────┘                │   │
│   └─────────┼───────────────┼─────────────────────────────────┘   │
│             │               │                                      │
│             │               ▼                                      │
│             │        ┌──────────────┐                              │
│             │        │  Amazon ECR   │                              │
│             │        │  (image store)│                              │
│             │        └──────────────┘                              │
│             ▼                                                      │
│      ┌──────────────┐        ┌──────────────┐                      │
│      │ CloudWatch    │──────▶│  SNS topic    │──────▶ Email alert   │
│      │ alarms        │       │  (alerts)     │                      │
│      │ CPU / status  │       └──────────────┘                      │
│      │ check / mem /│                                               │
│      │ disk         │                                               │
│      └──────────────┘                                               │
│                                                                     │
│  Security group: 22 (SSH) from operator IP only                    │
│                  8501 (app) from anywhere                          │
│                  8080 (Jenkins) from operator IP only               │
└───────────────────────────────────────────────────────────────────┘
```

## Design decisions & why

- **Single public subnet, no NAT gateway.** A NAT gateway costs money and isn't needed when the only instance already needs a public IP anyway (it serves the app directly). If this were a multi-tier app with private backend instances, a NAT gateway would be the right call — worth saying out loud in an interview to show you know the tradeoff, not just that you avoided it to save money.
- **Jenkins and the app share one EC2 host.** Realistic for a personal/free-tier project. In a team setting, Jenkins would run on its own host (or as a managed service) so a noisy build doesn't starve the running app of CPU/memory — also worth mentioning as a known limitation.
- **IAM instance profile instead of access keys.** The host authenticates to ECR and CloudWatch using the role attached to it, not long-lived credentials sitting in Jenkins config or `~/.aws/credentials`. This is the single biggest "do you understand AWS security" tell in a project like this.
- **ECR image scanning on push** catches known CVEs in dependencies without extra tooling.
- **CloudWatch agent for memory/disk.** EC2's built-in metrics stop at CPU, network, and disk I/O — they don't include memory or disk *usage*, which is what actually causes outages. The agent is what closes that gap, and it's a detail a lot of similar resume projects miss.

## What's intentionally left out (for a v2 / to mention as "next steps")

- Multi-AZ / auto-scaling group — overkill for a single demo app, but the obvious next step if asked "how would you make this highly available?"
- A load balancer in front of the app (would also enable HTTPS via ACM).
- Blue/green or canary deploys — right now `Deploy` is a straight stop/start, so there's a few seconds of downtime per deploy.
- Centralizing container logs into CloudWatch Logs (currently only `docker logs` on the host).
