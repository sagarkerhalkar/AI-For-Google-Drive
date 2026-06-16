from __future__ import annotations
import argparse, os, socket, sys
RESERVED = {80, 8080, 2277, 2278, 5433, 9000}
DEFAULTS = {"WEB_PORT": 3000, "API_PORT": 8000, "POSTGRES_PORT": 5434}

def is_listening(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.3)
        return sock.connect_ex(("127.0.0.1", port)) == 0

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check-live", action="store_true")
    args = parser.parse_args()
    ports = {name: int(os.getenv(name, default)) for name, default in DEFAULTS.items()}
    errors = []
    for name, port in ports.items():
        if port in RESERVED: errors.append(f"{name} uses reserved port {port}")
    if len(set(ports.values())) != len(ports): errors.append("Project host ports must be unique")
    if args.check_live:
        for name, port in ports.items():
            if is_listening(port) and name != "POSTGRES_PORT": errors.append(f"{name} port {port} is already listening")
            if name == "POSTGRES_PORT" and not is_listening(port): errors.append(f"PostgreSQL port {port} is not listening")
    if errors:
        print("Port validation failed:")
        for error in errors: print(f" - {error}")
        return 1
    print("Port policy passed:", ports)
    return 0
if __name__ == "__main__": raise SystemExit(main())
