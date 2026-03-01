import subprocess
import time
import sys
import threading

def start_flask():
    """Starts the Flask application."""
    print("Starting Flask app...")
    subprocess.run([sys.executable, "app.py"])

def start_tunnel():
    """Starts the SSH tunnel to localhost.run."""
    print("Starting SSH tunnel...")
    # Wait a bit for Flask to start
    time.sleep(3)
    
    # Reverting to localhost.run as serveo.net connection dropped
    cmd = ["ssh", "-o", "StrictHostKeyChecking=no", "-R", "80:localhost:5000", "nokey@localhost.run"]
    
    print("\n" + "="*50)
    print("   PUBLIC LINK GENERATION IN PROGRESS...")
    print("="*50 + "\n")

    try:
        # Run SSH command and pipe output to stdout so user can see the link
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1
        )

        while True:
            output = process.stdout.readline()
            if output == '' and process.poll() is not None:
                break
            if output:
                print(output.strip())
                # Highlight the URL if found
                if "localhost.run" in output and "http" in output:
                     print("\n" + "*"*50)
                     print(f" DEMO LINK: {output.strip()}")
                     print("*"*50 + "\n")
            
            # Print stderr as well for errors
            err = process.stderr.readline()
            if err:
                print(f"[SSH INFO] {err.strip()}")

    except Exception as e:
        print(f"Tunnel error: {e}")

if __name__ == "__main__":
    # Create threads
    flask_thread = threading.Thread(target=start_flask)
    tunnel_thread = threading.Thread(target=start_tunnel)

    # Start threads
    flask_thread.start()
    tunnel_thread.start()

    # Join threads (this keeps the script running)
    flask_thread.join()
    tunnel_thread.join()
