from app.auction.client import Client
from app.auction.process import Action
from app.auction.process import ActionMessage
from app.auction.process import AuctionProcess
from app.auction.process import Bid


class AllInClient(Client):
    """每轮都出同一个固定价"""

    def __init__(self, amount: int) -> None:
        self.amount: int = amount

    def notify(self, message: str, data: object) -> None:
        pass

    def act(self) -> list[Action]:
        return [(ActionMessage.BID, Bid(self, self.amount))]


class OutbidClient(Client):
    """竞价型买家：自己不领先时，在当前最高价上加 step 出价，直到 max_amount 为止"""

    def __init__(self, step: int, max_amount: int) -> None:
        self.step: int = step
        self.max_amount: int = max_amount
        self.leader: Bid | None = None

    def notify(self, message: str, data: object) -> None:
        if message == AuctionProcess.MESSAGE_BID_OVERTAKEN and isinstance(data, Bid):
            self.leader = data

    def act(self) -> list[Action]:
        if self.leader is not None and self.leader.client is self:
            return []

        price = (self.leader.amount if self.leader else 0) + self.step
        if price > self.max_amount:
            return []

        return [(ActionMessage.BID, Bid(self, price))]


class TattlerClient(Client):
    """旁观者：不出价，只把收到的消息和每轮状态打印出来"""

    def __init__(self) -> None:
        super().__init__()
        self.rounds: int = 0
        self.winner: Bid | None = None

    def notify(self, message: str, data: object) -> None:
        match (message, data):
            case (AuctionProcess.MESSAGE_STARTED, {"rounds": rounds}):
                print(f"拍卖开始，共 {rounds} 轮")

            case (
                AuctionProcess.MESSAGE_BID_OVERTAKEN,
                Bid(client=client, amount=amount),
            ):
                print(f"  {client} 出价 {amount}，成为当前最高价")
                self.winner = data  # type: ignore[assignment]

            case (AuctionProcess.MESSAGE_WINNER, Bid(client=client, amount=amount)):
                print(f"拍卖结束：{client} 以 {amount} 成交")

            case (AuctionProcess.MESSAGE_NO_WINNER, _):
                print("拍卖结束：流拍，没有人成交")

            case (message, data):
                print(f"  收到消息 {message}：{data}")

    def act(self) -> list[Action]:
        self.rounds = self.rounds + 1
        if self.winner is None:
            print(f"第 {self.rounds} 轮，当前还没有人领先")
        else:
            print(
                f"第 {self.rounds} 轮，当前领先：{self.winner.client} {self.winner.amount}"
            )
        return []


class SniperClient(Client):
    """狙击手：根据开拍时公布的总轮数倒数，只在最后一轮出价"""

    def __init__(self, amount: int) -> None:
        super().__init__()
        self.amount: int = amount
        self.rounds_remaining: int | None = None

    def notify(self, message: str, data: object) -> None:
        match (message, data):
            case (AuctionProcess.MESSAGE_STARTED, {"rounds": rounds}):
                self.rounds_remaining = rounds
            case _:
                pass

    def act(self) -> list[Action]:
        self._decrement_rounds_remaining()

        if self.rounds_remaining is not None and self.rounds_remaining == 0:
            return [(ActionMessage.BID, Bid(self, self.amount))]

        return []

    def _decrement_rounds_remaining(self) -> None:
        if not self.rounds_remaining:
            return

        self.rounds_remaining = self.rounds_remaining - 1
