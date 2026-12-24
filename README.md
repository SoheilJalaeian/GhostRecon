# GhostRecon

**[Open the interactive dashboard](http://127.0.0.1:8765/)** · [Quick start](#quick-start)

Start GhostRecon on your computer first. The dashboard link opens your own local instance. It does not connect to the repository owner's machine.

GhostRecon shows which applications are listening for TCP connections on your computer. Use it to find a port conflict, check whether a development server is bound to loopback, or compare the listener list before and after a software change.

The dashboard reads the operating system's socket table through `psutil`. It runs on IPv4 loopback, serves its own assets, and needs no Node.js runtime, cloud account, or API key. The original terminal scanner is available separately.

## Quick start

Use Python 3.11 or newer. From the project folder, create a virtual environment and install the package.

**Windows PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\python.exe -m ghostrecon
```

**Linux and macOS**

```sh
python3 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/python -m ghostrecon
```

Keep the terminal running while you use the dashboard. If the browser does not open, follow the URL printed in the terminal. Press **Ctrl+C** there to stop the server.

With the environment activated, run `ghostrecon` or `python -m ghostrecon`. Other useful commands include

| Command | Result |
| --- | --- |
| `python -m ghostrecon --no-browser` | Start the dashboard and print its URL without opening a tab |
| `python -m ghostrecon --port 0` | Pick an available local port if 8765 is busy |
| `python -m ghostrecon --json` | Print a single snapshot to standard output and exit |

## Find a port conflict

1. Press **/** and enter the port number, process name, PID, or address. Use **Filters** to narrow the results by IP version or bind scope.
2. Select a listener to see its owner and copy the endpoint. IPv4 and IPv6 listeners can share a port, so the number of listeners can exceed the number of unique ports.
3. After changing your application, select **Refresh**. The summary charts cover the entire snapshot. **Export** downloads all filtered rows across pages in CSV or JSON.

| Bind scope | Meaning |
| --- | --- |
| Loopback | A local address such as `127.0.0.1` or `::1` |
| Specific IP | One non-loopback address assigned to an interface |
| All interfaces | A wildcard address such as `0.0.0.0` or `::` |

Bind scope alone cannot establish reachability. Firewalls, routing, proxies, and dual-stack behavior matter. Service labels come from a short list of conventional port assignments. Verify the actual application using the process name and PID.

## Track changes

Open **Baseline** and save a snapshot. Start or stop a local application, select **Refresh**, then open **Changes**. GhostRecon compares IP version, local address, and port, then checks process names. Starting the same process under a different PID does not trigger an alert. If permissions change, the owner may appear to change as well.

Each baseline is stored in browser local storage for the current host and dashboard origin. Return using the same browser profile and port to access it. **Clear** removes the saved baseline. Using a different port, private browsing, or clearing site data can make a baseline unavailable.

## Privacy and limitations

- Use the dashboard on a trusted computer. It has no login. Other local processes can query the loopback server. Avoid forwarding its port or publishing it through a proxy.
- Baselines and exports can include the machine name, IP addresses, ports, PIDs, and process names. Review them before sharing. Another app served from the same browser origin could access a stored baseline.
- Snapshots cover TCP listeners visible to the current user. They omit UDP, established sessions, and the running dashboard's own listener. A separate `--json` invocation can see a running dashboard.
- Some operating systems restrict socket information. Missing owners appear as unavailable. Linux may omit entries silently, and macOS may deny access to the system-wide table. Check your operating system's permissions if the table is incomplete or unavailable.
- Snapshots update on demand. A listener that appears and disappears between refreshes may go undetected.

## Original command-line interface

Install the optional dependencies with `python -m pip install ".[cli]"`. From the source folder, `python ghostrecon.py` still opens the interactive terminal interface. An installed copy also supports `python -m ghostrecon.cli`. The `-q` flag selects quick mode.

The terminal scanner makes active TCP connections. Only use it on systems you own or have explicit permission to test. Its results are separate from the local inventory dashboard.

## Contributing

Use an activated virtual environment and run `python -m pip install -e ".[cli]"` for development. The Python tests use mocked DNS and sockets for the scanner and a temporary loopback server for dashboard checks. The JavaScript tests use Node.js 22.12 or later with no npm packages.

```sh
python run_tests.py
node --test tests/dashboard.test.mjs
```

- `ghostrecon/inventory.py` reads and classifies listeners.
- `ghostrecon/dashboard.py` serves the dashboard and provides JSON output.
- `ghostrecon/static/` contains the UI, comparison logic, and export code.
- `ghostrecon/cli.py`, `scanner.py`, and `utils.py` implement the original terminal workflow.

Include a regression test for behavior changes. Use invented hostnames, addresses, and process names in examples and test fixtures. For a UI change, check narrow and wide layouts, keyboard access, and both color themes.

## License

[MIT](LICENSE)
