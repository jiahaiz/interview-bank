from app.auction.clients import AllInClient
from app.auction.clients import OutbidClient
from app.auction.clients import SniperClient
from app.auction.processes import RoundsAuctionProcess
from tests.framework import AuctionCase


class RoundExtensionTests(AuctionCase):
    """任务 1：轮次延长"""

    def test_sudden_death_unchanged(self) -> None:
        """不传延长参数时保持原样：固定 3 轮，竞价被截断，bob 以 300 成交"""
        alice = OutbidClient(50, 400)
        bob = OutbidClient(50, 500)

        auction = RoundsAuctionProcess(3)
        self.add_clients(auction, alice, bob)

        auction.start()
        self.assert_rounds(3)
        self.assert_won(auction, bob, 300)

    def test_extending_lets_bidding_war_finish(self) -> None:
        """延长模式：竞价一直打到 alice 出不起为止，bob 以 400 成交"""
        alice = OutbidClient(50, 400)
        bob = OutbidClient(50, 500)

        auction = RoundsAuctionProcess(3, threshold=2, round_extension=2)
        self.add_clients(auction, alice, bob)

        auction.start()
        self.assert_won(auction, bob, 400)

    def test_sniped_bidder_can_reply(self) -> None:
        """狙击手在最后一轮出 300，延长后 bob 还价 350 成交"""
        bob = OutbidClient(50, 500)
        sniper = SniperClient(300)

        auction = RoundsAuctionProcess(5, threshold=2, round_extension=2)
        self.add_clients(auction, bob, sniper)

        auction.start()
        self.assert_won(auction, bob, 350)

    def test_repeating_same_bid_does_not_extend(self) -> None:
        """每轮都出同一个价，没有刷新最高价，拍卖照常 5 轮结束"""
        all_in = AllInClient(200)

        auction = RoundsAuctionProcess(5, threshold=2, round_extension=2)
        self.add_clients(auction, all_in)

        auction.start()
        self.assert_rounds(5)
