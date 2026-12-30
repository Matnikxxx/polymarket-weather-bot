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
    cc = sub.add_parser("crypto-collect")
    cc.add_argument("--since", default="2026-10-01")
    cc.add_argument("--until", default="2026-12-28")
    cc.add_argument("--workers", type=int, default=8)
    sub.add_parser("crypto-analyse")
    sub.add_parser("mm-backtest")
    sub.add_parser("latency")
    tc = sub.add_parser("tennis-collect")
    tc.add_argument("--tours", default="atp,wta,itf")
    tc.add_argument("--workers", type=int, default=8)
    sub.add_parser("tennis-analyse")
    sub.add_parser("esports-collect")
    hp_ = sub.add_parser("hok-paper")
    hp_.add_argument("--league", default="hok", choices=["hok", "nhl"])
    sub.add_parser("nba-collect")
    sub.add_parser("nba-analyse")
    sub.add_parser("cbb-collect")
    sub.add_parser("cbb-analyse")
    sub.add_parser("nhl-collect")
    sub.add_parser("nhl-analyse")
    sub.add_parser("esports-analyse")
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
    elif a.cmd == "crypto-collect":
        from .crypto import collect as cc
        print(json.dumps(cc.run(Client(min_interval_s=0.0), dt.date.fromisoformat(a.since),
                                dt.date.fromisoformat(a.until), workers=a.workers), indent=1))
    elif a.cmd == "crypto-analyse":
        from .crypto import analysis as ca
        ca.main()
    elif a.cmd == "tennis-collect":
        from .tennis import collect as tcol
        print(json.dumps(tcol.run(Client(min_interval_s=0.0), tuple(a.tours.split(",")), workers=a.workers), indent=1))
    elif a.cmd == "tennis-analyse":
        from .tennis import analysis as tan
        tan.main()
    elif a.cmd == "nba-collect":
        from .tennis import collect as tcol
        print(json.dumps(tcol.run(Client(min_interval_s=0.0), ("nba",), out="data/nba/matches.jsonl"), indent=1))
    elif a.cmd == "nba-analyse":
        from .tennis import analysis as tan
        tan.main("data/nba/matches.jsonl", md="NBA.md", name="nba", title="Polymarket NBA vs Elo")
    elif a.cmd == "cbb-collect":
        from .tennis import collect as tcol
        print(json.dumps(tcol.run(Client(min_interval_s=0.0), ("cbb",), out="data/cbb/matches.jsonl"), indent=1))
    elif a.cmd == "cbb-analyse":
        from .tennis import analysis as tan
        tan.main("data/cbb/matches.jsonl", md="CBB.md", name="cbb", title="Polymarket college basketball vs Elo")
    elif a.cmd == "nhl-collect":
        from .tennis import collect as tcol
        print(json.dumps(tcol.run(Client(min_interval_s=0.0), ("nhl",), out="data/nhl/matches.jsonl"), indent=1))
    elif a.cmd == "nhl-analyse":
        from .tennis import analysis as tan
        tan.main("data/nhl/matches.jsonl", md="NHL.md", name="nhl", title="Polymarket NHL vs Elo")
    elif a.cmd == "hok-paper":
        from . import hok_paper
        print(json.dumps(hok_paper.run(Client(min_interval_s=0.0), a.league), indent=1))
    elif a.cmd == "esports-collect":
        from .tennis import collect as tcol
        print(json.dumps(tcol.run(Client(min_interval_s=0.0), tuple(tcol.ESPORTS), out="data/esports/matches.jsonl"),
                         indent=1))
    elif a.cmd == "esports-analyse":
        from .tennis import analysis as tan
        tan.main("data/esports/matches.jsonl", md="ESPORTS.md", name="esports", title="Polymarket esports vs Elo")
    elif a.cmd == "latency":
        from .crypto import lag
        lag.main()
    elif a.cmd == "mm-backtest":
        from .crypto import mm
        mm.main()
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
