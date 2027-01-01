# Running open-weight models on a Slurm cluster

One batch job per model: it starts `ollama serve` on its GPU node, runs `inspect eval` against
it, records run metadata, and stops the server. Nothing runs on the login node.

Set these for your site (for example in an ignored `scripts/cluster/<site>.env`):

| Variable | Meaning |
|---|---|
| `GFBENCH_HOST` | ssh host of the cluster |
| `GFBENCH_REMOTE_DIR` | work dir on the cluster |
| `GFBENCH_REMOTE` | `host:work-dir`, used by `sync.sh` and `fetch_logs.sh` |
| `GFBENCH_DIR` | the same work dir as an absolute path, read by the batch scripts |
| `GFBENCH_SCRATCH` | model store and uv cache |
| `GFBENCH_ENV_FILE` | credentials file on the cluster, mode 600, in a private folder |
| `GFBENCH_SBATCH_DEFAULTS` | site options such as partition and account |

```bash
scripts/cluster/sync.sh                      # copies the code, never .env or logs
MODEL=gemma4:31b GPU_TYPE=l40 TIME=04:00:00 scripts/cluster/submit.sh
scripts/cluster/fetch_logs.sh logs/cluster/<run>
```

Run `scripts/cluster/setup.sbatch` once first. Partition names in the `#SBATCH` lines are
examples. The 300-second working limit makes accuracy depend on GPU speed: do not rank models
that ran on different cards.
