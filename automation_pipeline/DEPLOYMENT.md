# Embedding Automation Deployment Guide

Instructions for bringing up the embedding automation pipeline as a Docker container on a fresh EC2 instance and wiring it to the main CommuniLab service.

---

## 1. Prerequisites

| Component | Requirement |
|-----------|-------------|
| OS        | Amazon Linux 2023 or Ubuntu 22.04+ with Docker installed. |
| Permissions | IAM role or credentials that can access `resume-samples-commuilab-2025` (optional upload), `communilab-artifacts-2025` (artifact snapshots), Bedrock, and SSM `SendCommand`. |
| Network   | Outbound HTTPS to S3, Bedrock, Ollama endpoint (`OLLAMA_HOST`), and SSM. |
| Tools     | Docker 24+, AWS CLI v2, Git. |

---

## 2. Prepare the main service host

1. Copy the sync script onto the recommendation server (private subnet host `i-0c63676799482bcd8`):

   ```bash
   sudo mkdir -p /opt/communi/bin
   sudo cp automation_pipeline/scripts/sync_main_server_from_s3.sh /opt/communi/bin/sync_from_s3.sh
   sudo chmod +x /opt/communi/bin/sync_from_s3.sh
   ```

2. Ensure the host’s IAM role can read `communilab-artifacts-2025`. Adjust the script defaults if your data paths differ:

   - `COMMUNI_DATA_DIR` (default `/app/backend/api/data`)
   - `COMMUNI_VECTOR_DIR` (default `/app/backend/api/python/faiss_ollama_index`)
   - `COMMUNI_SERVICE_NAME` / `COMMUNI_RESTART_SERVICE` if you want to skip the restart.

3. The server must be managed by AWS Systems Manager (SSM Agent + `AmazonSSMManagedInstanceCore` role) so RunCommand can trigger the script.

---

## 3. Configure the pipeline instance

1. Clone the repository and switch to the `embedding-automation` branch.
   ```bash
   git clone https://github.com/hairetotaton/aws_ip_communilab.git
   cd aws_ip_communilab
   git checkout embedding-automation
   ```

2. Copy `env.list` and update secrets if needed. Important entries:
   - `OLLAMA_HOST`, `OLLAMA_MODEL`
   - `INFERENCE_PROFILE_ARN`
   - `ARTIFACT_S3_BUCKET=communilab-artifacts-2025`
   - `ARTIFACT_S3_PREFIX=snapshots`
   - `SSM_SYNC_INSTANCE_ID=i-0c63676799482bcd8`
   - `SSM_SYNC_COMMAND=/opt/communi/bin/sync_from_s3.sh {timestamp}`

3. Build the Docker image (same setup as EC2 deployment):
   ```bash
   docker build -t communilab-pipeline .
   ```

4. Run the container, mounting the repo so outputs write to the host:
   ```bash
   docker run --rm -it \
     --env-file env.list \
     -v $(pwd):/app \
     -p 8001:8001 \
     communilab-pipeline bash
   ```

   - Inside the container you can start the Flask dashboard (`FLASK_SECRET_KEY=dev python app.py`) or execute scripts directly.

---

## 4. Running the pipeline

Within the container (or on bare metal with the virtualenv) run:

```bash
python automation_pipeline/run_pipeline.py \
  --word-dir resume \
  --word-pdf-dir pdf_docs \
  --resume-dir resume \
  --resume-images-dir resume_images \
  --resume-csv resume_data.csv
# add other flags as needed
```

Key behaviours:

- Step 4 uploads outputs to `s3://communilab-artifacts-2025/snapshots/prod/<category>/<timestamp>/...`.
- After a successful upload, `run_pipeline.py` renders the `SSM_SYNC_COMMAND` template, fills in the `{timestamp}` placeholder, and issues an SSM RunCommand so the main service host runs `/opt/communi/bin/sync_from_s3.sh`.
- The sync script pulls the matching snapshot (`structured/`, `filtering/`, `vector_index/`) into `/app/backend/api/data/` and `/app/backend/api/python/faiss_ollama_index/` and restarts the backend service.

---

## 5. Monitoring & troubleshooting

- **Pipeline logs**: view container stdout or `/app/logs/`.
- **S3 snapshots**: `aws s3 ls s3://communilab-artifacts-2025/snapshots/prod/structured/`.
- **SSM status**: `aws ssm list-commands --filters Key=InstanceId,Values=i-0c63676799482bcd8`.
- **Main server sync logs**: `journalctl -u communi-backend` (if restarting) or `/var/log/messages` where the script logs `[sync_from_s3]`.

If the SSM command fails (e.g., script missing or IAM denied), the pipeline prints `Failed to invoke SSM sync`, but the S3 artifacts remain intact. Re-run the script manually once the issue is fixed:

```bash
aws ssm send-command \
  --instance-ids i-0c63676799482bcd8 \
  --document-name "AWS-RunShellScript" \
  --comment "Manual CommuniLab sync" \
  --parameters commands='["/opt/communi/bin/sync_from_s3.sh 20241007T091200Z"]'
```
