from flask import Flask, render_template, request, redirect
from kubernetes import client, config
import sqlite3
import uuid

app = Flask(__name__)

# Load K8s config (In-cluster if running in a pod)
try:
    config.load_in_cluster_config()
except:
    config.load_kube_config()

DB_PATH = "/app/data/jobs.db"

@app.route('/')
def index():
    # Fetch existing results from the DB to show on the page
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT title, timestamp FROM jobs ORDER BY timestamp DESC LIMIT 10")
    results = cursor.fetchall()
    conn.close()
    return render_template('index.html', results=results)

@app.route('/run-job', methods=['POST'])
def run_job():
    # Get values from the browser form
    role = request.form.get('role')
    location = request.form.get('location')
    stack = request.form.get('stack')
    
    # Create a unique name for this specific job run
    job_name = f"job-hunt-{uuid.uuid4().hex[:6]}"

    # Define the K8s Job Object
    batch_v1 = client.BatchV1Api()
    job = client.V1Job(
        api_version="batch/v1",
        kind="Job",
        metadata=client.V1ObjectMeta(name=job_name),
        spec=client.V1JobSpec(
            template=client.V1PodTemplateSpec(
                spec=client.V1PodSpec(
                    containers=[
                        client.V1Container(
                            name="worker",
                            image="your-repo/ai-agent-job-hunter:latest", # Your existing agent image
                            env=[
                                client.V1EnvVar(name="TARGET_ROLE", value=role),
                                client.V1EnvVar(name="TARGET_LOCATION", value=location),
                                client.V1EnvVar(name="TECH_STACK", value=stack),
                                client.V1EnvVar(name="GEMINI_API_KEY", value="YOUR_KEY_HERE")
                            ],
                            volume_mounts=[client.V1VolumeMount(name="data", mount_path="/app/data")]
                        )
                    ],
                    restart_policy="Never",
                    volumes=[client.V1Volume(name="data", persistent_volume_claim=client.V1PersistentVolumeClaimVolumeSource(claim_name="agent-pvc"))]
                )
            ),
            backoff_limit=0
        )
    )
    
    batch_v1.create_namespaced_job(namespace="default", body=job)
    return redirect('/')

if __name__ == "__main__":
    app.run(host='0.0.0.0', port=5000)
