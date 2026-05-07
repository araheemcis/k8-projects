import os
import time
import sqlite3
from flask import Flask, request, render_template, redirect, url_for
from kubernetes import client, config

app = Flask(__name__)

# Shared NFS path for the SQLite database
DB_PATH = "/app/data/jobs.db"

def get_results_from_db():
    """Fetches jobs belonging to the most recent run_id found in the DB."""
    results = []
    if os.path.exists(DB_PATH):
        try:
            conn = sqlite3.connect(DB_PATH)
            cur = conn.cursor()
            # Subquery finds the latest run_id, then we pull all jobs for it
            query = """
                SELECT title, timestamp FROM jobs 
                WHERE job_run_id = (SELECT job_run_id FROM jobs ORDER BY id DESC LIMIT 1)
                ORDER BY id DESC
            """
            cur.execute(query)
            results = cur.fetchall()
            conn.close()
        except Exception as e:
            print(f"Database Read Error: {e}")
    return results

def init_k8s():
    try:
        config.load_incluster_config()
    except Exception:
        config.load_kube_config()
    return client.BatchV1Api()

batch_api = init_k8s()

@app.route('/')
def index():
    results = get_results_from_db()
    return render_template('index.html', results=results)

@app.route('/run-job', methods=['POST'])
def run_job():
    if not batch_api:
        return "K8s API Error", 500

    role = request.form.get('role', 'System Admin')
    location = request.form.get('location', 'Remote')
    stack = request.form.get('stack', 'AIX, RHEL, Ansible')

    # Generate the unique Run ID
    run_id = str(int(time.time()))
    job_name = f"ai-agent-job-{run_id}"

    job_manifest = {
        "apiVersion": "batch/v1",
        "kind": "Job",
        "metadata": {"name": job_name},
        "spec": {
            "template": {
                "spec": {
                    "containers": [{
                        "name": "agent",
                        "image": "araheemcis/ai-agent-job-hunter:v4",
                        "env": [
                            {"name": "JOB_RUN_ID", "value": run_id},
                            {"name": "TARGET_ROLE", "value": role},
                            {"name": "TARGET_LOCATION", "value": location},
                            {"name": "TECH_STACK", "value": stack},
                            {"name": "GEMINI_API_KEY", "value": os.environ.get("GEMINI_API_KEY", "")}
                        ],
                        "volumeMounts": [{"name": "shared-data", "mountPath": "/app/data"}]
                    }],
                    "volumes": [{
                        "name": "shared-data",
                        "persistentVolumeClaim": {"claimName": "ai-agent-cluster-pvc"}
                    }],
                    "restartPolicy": "Never"
                }
            },
            "backoffLimit": 1,
            "ttlSecondsAfterFinished": 600
        }
    }

    try:
        batch_api.create_namespaced_job(namespace="default", body=job_manifest)
        return redirect(url_for('index'))
    except Exception as e:
        return f"Error: {e}", 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
