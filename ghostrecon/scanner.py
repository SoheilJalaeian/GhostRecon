import socket
import concurrent.futures
import time
from rich.progress import Progress
from rich.console import Console
from .services import get_service_name

console = Console()

class PortScanner:
    def __init__(self, target, ports, max_threads):
        self.target = target
        self.ports = ports
        self.max_threads = max_threads
        self.timeout = 1

    def check_port(self, port):
        """Try to connect to a port and return whether it's open."""
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            sock.settimeout(self.timeout)
            result = sock.connect_ex((self.target, port))
            if result == 0:
                service = get_service_name(port)
                return port, True, service
            return port, False, None
        except socket.timeout:
            console.print(f"[yellow]Warning: Port {port} scan timed out[/yellow]")
            return port, False, None
        except ConnectionRefusedError:
            return port, False, None
        except socket.gaierror as e:
            console.print(f"[yellow]Warning: DNS resolution failed for port {port}: {str(e)}[/yellow]")
            return port, False, None
        except OSError as e:
            console.print(f"[yellow]Warning: Network error on port {port}: {str(e)}[/yellow]")
            return port, False, None
        finally:
            sock.close()

    def run(self):
        """Run the port scanner with progress bar."""
        start_time = time.time()
        results = {}

        try:
            with Progress() as progress:
                task = progress.add_task("[cyan]Scanning ports...", total=len(self.ports))

                with concurrent.futures.ThreadPoolExecutor(max_workers=self.max_threads) as executor:
                    future_to_port = {
                        executor.submit(self.check_port, port): port 
                        for port in self.ports
                    }

                    for future in concurrent.futures.as_completed(future_to_port):
                        port = future_to_port[future]
                        try:
                            port, is_open, service = future.result()
                            results[port] = (is_open, service)
                            progress.update(task, advance=1)
                        except Exception as e:
                            console.print(f"[red]Error processing port {port}: {str(e)}[/red]")
                            results[port] = (False, None)
                            progress.update(task, advance=1)

        except Exception as e:
            console.print(f"[red]Fatal error during scan: {str(e)}[/red]")
            return {}, 0

        end_time = time.time()
        return results, end_time - start_time
