## Overview

This repo implements a small, round-based auction system which loosely models
a websocket pattern. Clients join an `AuctionProcess` and implement bidding
strategies (e.g. bid everything every round, snipe in the last round, or just
observe and print) to try to win the auction.

### Organization

```
app/
  __main__.py            entry point; wires up a sample auction and clients
  auction/
    client.py            Client abstract base class
    clients.py           concrete clients: AllInClient, SniperClient, TattlerClient
    process.py           AuctionProcess abstract base class, Bid, Action types
    processes.py         RoundsAuctionProcess: runs a fixed number of bidding rounds

tests/
  __main__.py            custom test runner/CLI (built on unittest)
  framework/             AuctionCase base test case + spying/assertion helpers
  client_tests.py        tests for the client bidding strategies
```

### Running the auction process

Using Python:
```shell
python -m app
```

Using uv:
```shell
uv run -m app
```

## Tests

Tests are written with `unittest`, but run through a custom runner
(`tests/__main__.py`) that discovers files matching `*_tests.py`, supports
running a single file/class/method/line, and prints colorized pass/fail
output.

Run the full suite via the `bin/test` script:
```shell
bin/test
```

Narrow to a specific file, class, method, or line:
```shell
bin/test tests/client_tests.py
bin/test tests/client_tests.py::ClientTests
bin/test tests/client_tests.py::ClientTests::test_sniper_equal_bid
bin/test tests/client_tests.py:41
```

Show print output from tests:
```shell
bin/test --with-output
```

`bin/test` is a thin wrapper around `uv run python -m tests`, so that also
works directly if you prefer.
