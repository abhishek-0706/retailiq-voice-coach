# Google Cloud deployment

The same FastAPI server serves the browser and WebSocket relay. Deploy the Dockerfile to Cloud Run, keep the API key in Secret Manager, and mount a private Cloud Storage bucket at `/data` for this single-instance prototype. The published key must never be embedded in a browser bundle, image, Git commit or demo recording.

Required project services: Cloud Run, Cloud Build, Artifact Registry, Secret Manager and Cloud Storage. Use a dedicated service account with read access to the one Gemini API-key secret and object access only to the prototype's data bucket.

Suggested limits: minimum instances 0, maximum instances 1, concurrency 4, request timeout 300 seconds, memory 512 MiB. The application caps voice sessions at 90 seconds by default. A 5 MB upload limit applies to flyers.

Set `RETAILIQ_DATA_DIR=/data`. Sample flyers and draft fact packs are bundled; recorded conversations and uploads are runtime data. With no durable mount, state is lost when a container is replaced. A public hackathon demo uses shared trainer/associate roles for demonstration; it is not a production multi-tenant service.

For a production rollout, replace the local adapter with an authenticated transactional database, role-based trainer/manager access and a tenant-aware LMS/CRM connector. Do not infer successful external LMS delivery from an exported xAPI statement.

The deployment URL and validation status are recorded in `docs/SUBMISSION.md` once deployment succeeds. Cloud credits and billing credentials are managed outside this repository.

Cloud Run hosting uses the deployment project and its linked billing account. Gemini Developer API usage belongs to the project owning the configured API key; storing that key in Secret Manager does not move its API billing. This deployment uses the same supplied key verified during development.
