import argparse
import datetime as dt
import json
import logging

from .http import Client


def main(argv=None):
    ap = argparse.ArgumentParser(prog="pwb")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("collect")
    c.add_argument("--cities")
    c.add_argument("--top-cities", type=int, default=8)
    c.add_argument("--since", type=dt.date.fromisoformat)
    c.add_argument("--workers", type=int, default=8)
    sub.add_parser("enrich")
    b = sub.add_parser("backtest")
    b.add_argument("--model", default="v1", choices=["v1", "v2"])
    sub.add_parser("report")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    if a.cmd == "collect":
        from . import collect
        s = collect.run(Client(min_interval_s=0.0), a.cities.split(",") if a.cities else None, a.top_cities,
                        a.since, workers=a.workers)
        print(json.dumps(s, indent=1))
    elif a.cmd == "enrich":
        from . import enrich
        print(json.dumps(enrich.run(Client(min_interval_s=0.0)), indent=1))
    elif a.cmd == "backtest":
        from . import backtest
        backtest.main(model=a.model)
    elif a.cmd == "report":
        from . import report
        report.main()


if __name__ == "__main__":
    main()
