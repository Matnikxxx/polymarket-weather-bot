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
    sc = sub.add_parser("soccer-collect")
    sc.add_argument("--divs", default="E0,SP1,D1,I1,F1")
    sc.add_argument("--seasons", default="2526,2627")
    sc.add_argument("--workers", type=int, default=4)
    lc = sub.add_parser("longshot-collect")
    lc.add_argument("--min-volume", type=float, default=5e4)
    lc.add_argument("--workers", type=int, default=8)
    sub.add_parser("longshot-analyse")
    sub.add_parser("paper")
    sa = sub.add_parser("soccer-analyse")
    sa.add_argument("--tier", default="major", choices=["major", "minor"])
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
    elif a.cmd == "soccer-collect":
        from .sports import collect as sc
        print(json.dumps(sc.run(Client(min_interval_s=0.0), divs=a.divs.split(","), seasons=a.seasons.split(","),
                                workers=a.workers), indent=1))
    elif a.cmd == "longshot-collect":
        from . import longshot
        print(json.dumps(longshot.run_collect(Client(min_interval_s=0.0), a.min_volume, workers=a.workers), indent=1))
    elif a.cmd == "longshot-analyse":
        from . import longshot
        longshot.main()
    elif a.cmd == "paper":
        from . import paper
        res = paper.run(Client(min_interval_s=0.0))
        paper.write_md(res)
        print(json.dumps(res, indent=1))
    elif a.cmd == "soccer-analyse":
        from .sports import analysis, report as srep
        from .sports import fd
        divs = fd.MAJOR if a.tier == "major" else tuple(fd.MINOR)
        tag = "soccer" if a.tier == "major" else "soccer_minor"
        srep.write(analysis.main(leagues={fd.LEAGUES[d][0] for d in divs}, tag=tag),
                   path="SPORTS.md" if a.tier == "major" else "SPORTS_MINOR.md")
    elif a.cmd == "report":
        from . import report
        report.main()


if __name__ == "__main__":
    main()
