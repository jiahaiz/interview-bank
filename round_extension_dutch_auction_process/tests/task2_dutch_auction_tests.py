from app.auction.clients import AllInClient
from app.auction.processes import DutchAuctionProcess
from tests.framework import AuctionCase


class DutchAuctionTests(AuctionCase):
    """任务 2：荷兰式拍卖"""

    def test_sells_at_round_price(self) -> None:
        """500 起每轮降 30，买家最多出 300：第 8 轮价格降到 290 时成交，成交价 290"""
        buyer = AllInClient(300)

        auction = DutchAuctionProcess(start_price=500, decrement=30, floor_price=100)
        self.add_clients(auction, buyer)

        auction.start()
        self.assert_rounds(8)
        self.assert_won(auction, buyer, 290)

    def test_first_to_accept_ends_auction(self) -> None:
        """500 起每轮降 50：最多出 450 的买家在第 2 轮先接受，拍卖立即结束"""
        low = AllInClient(300)
        high = AllInClient(450)

        auction = DutchAuctionProcess(start_price=500, decrement=50, floor_price=100)
        self.add_clients(auction, low, high)

        auction.start()
        self.assert_rounds(2)
        self.assert_won(auction, high, 450)

    def test_no_winner_at_floor(self) -> None:
        """500 起每轮降 100，降到底价 100 仍没人接受：共 5 轮，流拍"""
        cheap = AllInClient(50)

        auction = DutchAuctionProcess(start_price=500, decrement=100, floor_price=100)
        self.add_clients(auction, cheap)

        auction.start()
        self.assert_rounds(5)
        self.assert_is_none(auction.highest_bid)
