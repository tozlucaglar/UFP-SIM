
import os

import subprocess
import time
import threading
import queue
import requests
import argparse # Import the argparse library

from pathlib import Path


def start_ors_server(ors_dir, memory="16g", config="ors-config.yml", jar_file="ors.jar",
                    timeout=1800, poll_interval=10):
    """
    Starts the ORS server as a subprocess and waits until the server is ready as determined by
    a health endpoint check, or until a timeout occurs.

    Parameters:
        ors_dir (str): Directory containing ors.jar and ors-config.yml.
        memory (str): Memory allocation for the JVM (e.g., "32g").
        config (str): Name/path of the ORS configuration file (relative to ors_dir).
        jar_file (str): Name of the ORS jar file (relative to ors_dir).
        timeout (int): Maximum time (in seconds) to wait for the server to become ready.
        poll_interval (int): Time (in seconds) between health endpoint checks.

    Returns:
        subprocess.Popen: Handle to the ORS process.
    """
    command = [
        "java",
        f"-Xmx{memory}",
        f"-Dors.config={config}",
        "-jar",
        jar_file
    ]

    process = subprocess.Popen(
        command,
        cwd=ors_dir,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True  # For text-mode streams.
    )

    print("Starting ORS server...")
    time.sleep(2)

    # Create queues to capture output from stdout and stderr.
    q_stdout = queue.Queue()
    q_stderr = queue.Queue()

    def enqueue_output(stream, q):
        for line in iter(stream.readline, ''):
            q.put(line)
        stream.close()

    # Start threads to read stdout and stderr.
    t_stdout = threading.Thread(target=enqueue_output, args=(process.stdout, q_stdout))
    t_stderr = threading.Thread(target=enqueue_output, args=(process.stderr, q_stderr))
    t_stdout.daemon = True
    t_stderr.daemon = True
    t_stdout.start()
    t_stderr.start()

    # Poll the health endpoint every 'poll_interval' seconds.
    start_time = time.time()
    last_poll = start_time
    initialized = False

    while time.time() - start_time < timeout:
        # Print any available output.
        try:
            while not q_stdout.empty():
                line = q_stdout.get_nowait()
                print(line, end='')
        except queue.Empty:
            pass
        try:
            while not q_stderr.empty():
                line = q_stderr.get_nowait()
                print(line, end='')
        except queue.Empty:
            pass

        # Poll every poll_interval seconds.
        if time.time() - last_poll >= poll_interval:
            try:
                response = requests.get("http://localhost:8082/ors/v2/health")
                response.raise_for_status()
                health_status = response.json()
                if health_status.get("status") == "ready":
                    print("\nORS is ready!")
                    initialized = True
                    break
                else:
                    print("\nStarting ORS server...!")
            except Exception as e:
                print(f"Health check error: {e}")
            last_poll = time.time()


    if not initialized:
        print(f"Timeout: ORS did not initialize within {timeout} seconds.")


    return process


if __name__ == "__main__":

    # --- Start of argparse implementation ---

    # Create the parser
    parser = argparse.ArgumentParser(
        description="Starts the OpenRouteService (ORS) server and waits for it to become healthy.")

    # Add the arguments, mapping them to the function parameters
    parser.add_argument(
        "--ors_dir",
        type=str,
        default=str(Path(__file__).resolve().parent / "ors-java"),
        help="The directory containing the ORS jar and configuration files."
    )
    parser.add_argument(
        "--memory",
        type=str,
        default="32g",
        help="Memory allocation for the JVM (e.g., '32g'). Default: 32g"
    )
    parser.add_argument(
        "--config",
        type=str,
        default="ors-config.yml",
        help="Name/path of the ORS configuration file. Default: ors-config.yml"
    )
    parser.add_argument(
        "--jar-file",
        type=str,
        default="ors.jar",
        help="Name of the ORS jar file. Default: ors.jar"
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=3600,
        help="Maximum time (in seconds) to wait for the server to become ready. Default: 3600"
    )
    parser.add_argument(
        "--poll-interval",
        type=int,
        default=10,
        help="Time (in seconds) between health endpoint checks. Default: 10"
    )

    # Parse the arguments from the command line
    args = parser.parse_args()

    # --- End of argparse implementation ---

    # Call the function with the parsed arguments
    process = start_ors_server(
        ors_dir=args.ors_dir,
        memory=args.memory,
        config=args.config,
        jar_file=args.jar_file,
        timeout=args.timeout,
        poll_interval=args.poll_interval
    )

    # The server will keep running until the script is terminated (e.g., with Ctrl+C).
    # You might want to add logic here to wait for the process or interact with it.
    print(f"\nORS server process started with PID: {process.pid}")
    print("The server will continue to run. Press Ctrl+C to terminate this script and the server.")

    try:
        # Wait for the process to terminate. This makes Ctrl+C work as expected.
        process.wait()
    except KeyboardInterrupt:
        print("\nTermination signal received. Shutting down ORS server...")
        process.terminate()
        process.wait()
        print("ORS server shut down.")

# if __name__ == "__main__":
# 	ors_directory = "C:/MUF4individuals/Last-mile/lib/ors/ors-java"  # Adjust as necessary.
# 	process = start_ors_server(ors_directory)
#     # The server will keep running until terminated.

