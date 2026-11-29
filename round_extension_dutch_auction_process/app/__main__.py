import sys
from collections.abc import Callable

from app.auction.client import Client
from app.auction.clients import AllInClient
from app.auction.clients import OutbidClient
from app.auction.clients import SniperClient
from app.auction.clients import TattlerClient
from app.auction.processes import DutchAuctionProcess
from app.auction.processes import RoundsAuctionProcess


def check(
    auction: RoundsAuctionProcess | DutchAuctionProcess,
    client: Client,
    amount: int,
    task: str,
) -> None:
    bid = auction.highest_bid
    actual = "流拍" if bid is None else f"{bid.client} 以 {bid.amount} 成交"
    if bid is not None and bid.client is client and bid.amount == amount:
        print(f"【通过】符合预期：{actual}")
    else:
        print(f"【未通过】预期 {client} 以 {amount} 成交，实际：{actual}。{task}")


def run_sudden_death() -> None:
    tattler = TattlerClient()
    sniper = SniperClient(500)
    all_in = AllInClient(200)

    print("设置：固定 10 轮；all_in 每轮出 200，sniper 只在最后一轮出 500")
    print("预期：sniper 以 500 成交\n")

    auction = RoundsAuctionProcess(10)
    auction.join(sniper)
    auction.join(all_in)
    auction.join(tattler)

    auction.start()
    check(auction, sniper, 500, "原有功能被改坏了")


def run_extending() -> None:
    tattler = TattlerClient()
    alice = OutbidClient(50, 400)
    bob = OutbidClient(50, 500)

    print(
        "设置：共 3 轮，threshold=2，round_extension=2；alice、bob 每次加价 50，最多分别出 400、500"
    )
    print("预期：竞价一直打到 alice 出不起为止，bob 以 400 成交\n")

    auction = RoundsAuctionProcess(3, threshold=2, round_extension=2)
    auction.join(alice)
    auction.join(bob)
    auction.join(tattler)

    auction.start()
    check(auction, bob, 400, "任务 1 还没完成：拍卖没有延长，竞价被截断了")


def run_dutch() -> None:
    tattler = TattlerClient()
    buyer = AllInClient(300)

    print("设置：起拍 500，每轮降 30，底价 100；buyer 最多出 300")
    print("预期：第 8 轮价格降到 290 时 buyer 接受，以 290 成交\n")

    auction = DutchAuctionProcess(start_price=500, decrement=30, floor_price=100)
    auction.join(tattler)
    auction.join(buyer)

    try:
        auction.start()
    except NotImplementedError as error:
        print(f"【未通过】任务 2 还没完成：{error}")
        return
    check(auction, buyer, 290, "任务 2 的结果不对")


SCENARIOS: dict[str, tuple[str, Callable[[], None]]] = {
    "固定": ("场景一：固定轮数（原有功能）", run_sudden_death),
    "延长": ("场景二：延长拍卖（任务 1）", run_extending),
    "荷兰": ("场景三：荷兰式拍卖（任务 2）", run_dutch),
}


def run() -> None:
    names = sys.argv[1:] or list(SCENARIOS)
    for name in names:
        if name not in SCENARIOS:
            print(f"没有这个场景：{name}。可选：{'、'.join(SCENARIOS)}")
            sys.exit(1)

    for name in names:
        title, scenario = SCENARIOS[name]
        print(f"\n===== {title} =====")
        scenario()


if __name__ == "__main__":
    run()
