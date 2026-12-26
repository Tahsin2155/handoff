import time
from handoff.hands import run

B = "./bin/agent-browser-0.45.0.exe"
for args in (['connect', '9222'], ["open", "https://example.com", "--json"], ["snapshot"], ["close"]):
    t = time.time()
    r = run(B, *args, timeout=30)
    print(args, f"{time.time() - t:.1f}s", r.exit_code, r.error)
    print("output: \n" + r.stdout[:600], "\n\nstderr: \n" + r.stderr[:300])