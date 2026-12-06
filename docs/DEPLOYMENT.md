# Google Cloud deployment

The same FastAPI server serves the browser and WebSocket relay. Deploy the Dockerfile to Cloud Run, authenticate Vertex AI using the Cloud Run service account, and mount a private Cloud Storage bucket at `/data` for this single-instance prototype. No API key is required by the hosted deployment. Credentials must never be embedded in a browser bundle, image, Git commit or demo recording.

Required project services: Cloud Run, Cloud Build, Artifact Registry, Vertex AI and Cloud Storage. Use a dedicated service account with Vertex AI User on the credited project and object access only to the prototype's data bucket.

Suggested limits: minimum instances 0, maximum instances 1, concurrency 4, request timeout 300 seconds, memory 512 MiB. The application caps voice sessions at 90 seconds by default. A 5 MB upload limit applies to flyers.

Set `RETAILIQ_DATA_DIR=/data`. Sample flyers and draft fact packs are bundled; recorded conversations and uploads are runtime data. With no durable mount, state is lost when a container is replaced. A public hackathon demo uses shared trainer/associate roles for demonstration; it is not a production multi-tenant service.

For a production rollout, replace the local adapter with an authenticated transactional database, role-based trainer/manager access and a tenant-aware LMS/CRM connector. Do not infer successful external LMS delivery from an exported xAPI statement.

The deployment URL and validation status are recorded in `docs/SUBMISSION.md` once deployment succeeds. Cloud credits and billing credentials are managed outside this repository.

Cloud Run, Storage and hosted Gemini inference now use the same deployment project and linked billing account. Set GEMINI_BACKEND=vertex, GOOGLE_CLOUD_PROJECT to the credited project, GOOGLE_CLOUD_LOCATION=global and GOOGLE_CLOUD_LIVE_LOCATION=us-central1. Use FACTS_MODEL=gemini-4-argon, FEEDBACK_MODEL=gemini-3.8-flash, LIVE_MODEL=gemini-3.8-live and LIVE_VOICE=Aoede. Remove the GEMINI_API_KEY secret mapping from the service; Vertex uses runtime ADC with no API-key fallback. Retaining an unused secret does not route requests through it. Local Developer API mode is available only when explicitly configured; its billing remains separate.
