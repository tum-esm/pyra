import json
import time
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
import packages

if __name__ == "__main__":
    username = input("Enter SNMPv3 username: ").strip("\n\t ")
    password = input("Enter SNMPv3 password: ").strip("\n\t ")

    ups = packages.core.interfaces.AEMETUPSInterface(
        ip="10.10.0.7", port=161, username=username, password=password
    )
    started_at = time.perf_counter()
    state = ups.get_current_state()
    elapsed = time.perf_counter() - started_at

    print(json.dumps(state, indent=2))
    print(f"Elapsed: {elapsed:.3f} s")
