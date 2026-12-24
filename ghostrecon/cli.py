#!/usr/bin/env python3
import argparse
import sys

try:
    from rich.console import Console
    from rich.table import Table
except ModuleNotFoundError:
    sys.exit('The terminal interface requires Rich. Install with python -m pip install ".[cli]"')

from .scanner import PortScanner
from .services import get_service_name
from .utils import validate_host, validate_port_range

console = Console()

def parse_arguments():
    parser = argparse.ArgumentParser(
        description="GhostRecon - Network Reconnaissance Tool",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter
    )
    parser.add_argument(
        "-p", "--ports",
        help="Port range to scan (e.g., 1-100 or 80,443,8080)",
        default="1-1000"
    )
    parser.add_argument(
        "-t", "--threads",
        help="Number of threads to use",
        type=int,
        default=50
    )
    parser.add_argument(
        "-q", "--quick",
        help="Perform quick scan of common ports",
        action="store_true"
    )
    return parser.parse_args()

def get_target_input():
    while True:
        console.print("[bold blue]Enter target host[/bold blue] (default: localhost): ", end="")
        target = input().strip() or "localhost"
        try:
            target_ip = validate_host(target)
            return target, target_ip
        except ValueError as e:
            console.print(f"Invalid hostname or IP address: {e}", style="red", markup=False)
        console.print("[yellow]Please try again with a valid hostname or IP address[/yellow]")

def get_yes_no_input(prompt, default="yes"):
    console.print(f"\n[bold blue]{prompt}[/bold blue] (yes/no) [default: {default}]: ", end="")
    response = input().strip().lower() or default
    return response.startswith('y')

def display_results(results, scan_time):
    if not results:
        console.print("[red]No results to display. Scan may have failed.[/red]")
        return

    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("Port", style="cyan")
    table.add_column("State", style="green")
    table.add_column("Service", style="yellow")

    open_ports = 0
    for port, (is_open, service) in sorted(results.items()):
        if is_open:
            open_ports += 1
            service_name = service if service else get_service_name(port)
            table.add_row(str(port), "OPEN", service_name)

    if open_ports > 0:
        console.print("\n[bold]Scan Results:[/bold]")
        console.print(table)
    else:
        console.print("\n[yellow]No open ports found.[/yellow]")

    console.print(f"\n[italic]Scan completed in {scan_time:.2f} seconds[/italic]")

def main():
    try:
        args = parse_arguments()

        while True:
            target, target_ip = get_target_input()

            try:
                if args.quick:
                    ports = [20, 21, 22, 23, 25, 53, 80, 110, 123, 143, 443, 465, 587, 993, 995, 3306, 3389, 5432, 8080]
                else:
                    ports = validate_port_range(args.ports)
            except ValueError as e:
                console.print(f"[red]Error: {str(e)}[/red]")
                sys.exit(1)

            if args.threads < 1 or args.threads > 100:
                console.print("[yellow]Warning: Thread count adjusted to safe range (1-100)[/yellow]")
                args.threads = max(1, min(100, args.threads))

            console.print(f"Starting scan on {target} ({target_ip})", style="bold blue", markup=False)
            console.print(f"[bold blue]Scanning {len(ports)} ports with {args.threads} threads[/bold blue]")

            scanner = PortScanner(target_ip, ports, args.threads)
            results, scan_time = scanner.run()

            display_results(results, scan_time)

            if not get_yes_no_input("Would you like to perform another scan?"):
                break

    except (KeyboardInterrupt, EOFError):
        console.print("\nStopped.")
    except Exception as e:
        console.print(f"Fatal error: {e}", style="red", markup=False)
        sys.exit(1)

if __name__ == "__main__":
    main()
