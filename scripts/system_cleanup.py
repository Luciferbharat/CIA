import os
import shutil

def cleanup():
    print("--- System Cleanup: Resetting for Fresh Start ---")
    
    paths_to_clear = [
        "data/signals/launch",
        "data/signals/regulatory",
        "data/signals/clinical",
        "data/signals/pricing",
        "data/signals/corporate",
        "data/signals/general_news",
        "data/vectors",
        "data/briefs",
        "data/incoming"
    ]
    
    files_to_delete = [
        "data/alerts.json",
        "data/last_ingest.txt",
        "backend_active.log",
        "ui_active.log"
    ]

    for path in paths_to_clear:
        if os.path.exists(path):
            print(f"Clearing directory: {path}")
            for filename in os.listdir(path):
                file_path = os.path.join(path, filename)
                try:
                    if os.path.isfile(file_path) or os.path.islink(file_path):
                        os.unlink(file_path)
                    elif os.path.isdir(file_path):
                        shutil.rmtree(file_path)
                except Exception as e:
                    print(f"  Failed to delete {file_path}. Reason: {e}")

    for file in files_to_delete:
        if os.path.exists(file):
            print(f"Deleting file: {file}")
            os.remove(file)

    print("\nCleanup Complete. System ready for fresh ingestion.")

if __name__ == "__main__":
    cleanup()
