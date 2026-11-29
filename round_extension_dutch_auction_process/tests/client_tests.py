from app.auction.clients import AllInClient
from app.auction.clients import SniperClient
from app.auction.clients import TattlerClient
from app.auction.processes import RoundsAuctionProcess
from tests.framework import AuctionCase


class ClientTests(AuctionCase):
    """原有测试：几种客户端的出价策略"""

    def test_all_in(self) -> None:
        """只有一个满价买家，拍 1 轮，它以 300 成交"""
        all_in = AllInClient(300)

        auction = RoundsAuctionProcess(1)
        self.add_clients(auction, all_in)

        auction.start()
        self.assert_won(auction, all_in, 300)

    def test_sniper(self) -> None:
        """狙击手在最后一轮出 500，超过每轮出 200 的买家"""
        tattler = TattlerClient()
        sniper = SniperClient(500)
        all_in = AllInClient(200)

        auction = RoundsAuctionProcess(3)
        self.add_clients(auction, tattler, sniper, all_in)

        auction.start()
        self.assert_won(auction, sniper, 500)
        self.assert_overtaken_by(0, None, all_in)
        self.assert_overtaken_by(2, all_in, sniper)

    def test_sniper_equal_bid(self) -> None:
        """出价相同时，先出价的人赢"""
        sniper = SniperClient(200)
        all_in = AllInClient(200)

        auction = RoundsAuctionProcess(3)
        self.add_clients(auction, sniper, all_in)

        auction.start()
        self.assert_won(auction, all_in, 200)

    def test_sniper_only_bids_final_round(self) -> None:
        """狙击手只在最后一轮出价"""
        sniper = SniperClient(200)

        auction = RoundsAuctionProcess(8)
        self.add_clients(auction, sniper)

        auction.start()
        for round in range(0, 6):
            self.assert_no_bids(round, sniper)

        self.assert_winner(7, sniper)
        self.assert_won(auction, sniper, 200)

    def test_all_in_agent_bids_every_time(self) -> None:
        """满价买家每轮都出价"""
        all_in = AllInClient(200)

        auction = RoundsAuctionProcess(10)
        self.add_clients(auction, all_in)

        auction.start()
        for round in range(0, 9):
            self.assert_bid(round, all_in, 200)
