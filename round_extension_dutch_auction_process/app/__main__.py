from app.auction.clients import AllInClient
from app.auction.clients import SniperClient
from app.auction.clients import TattlerClient
from app.auction.processes import RoundsAuctionProcess


def run() -> None:
    tattler = TattlerClient()
    sniper = SniperClient(500)
    all_in = AllInClient(200)

    auction = RoundsAuctionProcess(10)
    auction.join(sniper)
    auction.join(all_in)
    auction.join(tattler)

    auction.start()


if __name__ == "__main__":
    run()
