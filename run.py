import subprocess
import time
import os
import sys

def run_project():
    print("\n" + "="*50)
    print("   PHARMA MARKET INTELLIGENCE AGENT - STANDBY")
    print("="*50 + "\n")
    
    # 1. Start Backend
    print("[STEP 1/4] Starting Backend (AI Intelligence Engine)...")
    with open("backend_active.log", "w") as f_backend:
        backend_proc = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "8005"],
            stdout=f_backend,
            stderr=f_backend
        )
    
    # Wait for backend to be ready
    print("Waiting for backend to initialize (Model loading)...")
    time.sleep(25) # Increased to ensure all models load
    
    # 2. Sequential Scraper Wait
    print("[STEP 2/4] Waiting for Backend Health Check...")
    backend_ready = False
    for i in range(30):
        try:
            import requests as r
            res = r.get("http://127.0.0.1:8005/docs", timeout=1)
            if res.status_code == 200:
                backend_ready = True
                print("\nBackend is READY.")
                break
        except:
            pass
        sys.stdout.write(f"\r          Waiting: {'#'*(i+1)}{'.'*(29-i)}")
        sys.stdout.flush()
        time.sleep(2)
    
    if not backend_ready:
        print("\nWarning: Backend did not respond. Trying scraper anyway...")

    # 3. Trigger Scraper
    print("[STEP 3/4] Scrapping Fresh Market Data (Drugs & Pharma Only)...")
    try:
        subprocess.run([sys.executable, "scripts/startup_sync.py"])
    except Exception as e:
        print(f"Warning: Startup scrap failed: {e}")

    # Start Streamlit UI
    print("[STEP 4/4] Launching Competitive Dashboard...")
    os.environ["PYTHONPATH"] = "."
    with open("ui_active.log", "w") as f_ui:
        ui_proc = subprocess.Popen(
            [sys.executable, "-m", "streamlit", "run", "ui/app.py", "--server.port", "8505", "--server.address", "127.0.0.1"],
            stdout=f_ui,
            stderr=f_ui
        )

    print("\n" + "="*50)
    print("   SYSTEM IS LIVE & ANALYZED")
    print("   Dashboard: http://127.0.0.1:8505")
    print("="*50 + "\n")
    print("Press Ctrl+C to stop all services.")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nStopping services...")
        backend_proc.terminate()
        ui_proc.terminate()
        print("Done.")

if __name__ == "__main__":
    run_project()
