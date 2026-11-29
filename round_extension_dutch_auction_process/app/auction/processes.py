from app.auction.client import Client
from app.auction.process import Action
from app.auction.process import ActionMessage
from app.auction.process import AuctionProcess
from app.auction.process import Bid


class RoundsAuctionProcess(AuctionProcess):
    """升价拍卖：按轮次进行，出价高于当前最高价即领先，轮数用完时最高价成交"""

    def __init__(
        self,
        rounds: int,
        threshold: int | None = None,
        round_extension: int | None = None,
    ) -> None:
        super().__init__()
        self.bids: list[Bid] = []
        self.highest_bid: Bid | None = None
        self.rounds = rounds
        # 任务 1：两个参数都不传是「固定轮数」模式，都传是「延长」模式
        self.threshold = threshold
        self.round_extension = round_extension

    def join(self, participant: Client) -> None:
        self.participants.append(participant)

    def start(self) -> None:
        self._notify_all(AuctionProcess.MESSAGE_STARTED, {"rounds": self.rounds})

        # TODO 任务 1：现在轮数固定，需要支持「延长」模式
        for _round in range(self.rounds):
            for participant in self.participants:
                for message in participant.act():
                    self._handle_message(message)

        if self.highest_bid is None:
            self._notify_all(AuctionProcess.MESSAGE_NO_WINNER, None)
        else:
            self._notify_all(AuctionProcess.MESSAGE_WINNER, self.highest_bid)

    def _handle_message(self, action: Action) -> None:
        match action:
            case (ActionMessage.BID, Bid(client=client, amount=amount)):
                self._bid(client, amount)
            case _:
                print(f"无法处理的动作：{action}")

    def _bid(self, participant: Client, amount: int) -> None:
        bid = Bid(client=participant, amount=amount)
        self.bids.append(bid)
        overtaken: bool = False

        if self.highest_bid is None:
            self.highest_bid = bid
            overtaken = True

        elif self.highest_bid and self.highest_bid.amount < amount:
            self.highest_bid = bid
            overtaken = True

        if overtaken:
            self._notify_all(AuctionProcess.MESSAGE_BID_OVERTAKEN, self.highest_bid)


class DutchAuctionProcess(AuctionProcess):
    """荷兰式拍卖（降价拍卖）：价格从 start_price 开始，每轮下降 decrement，最低到 floor_price"""

    def __init__(self, start_price: int, decrement: int, floor_price: int) -> None:
        super().__init__()
        self.start_price = start_price
        self.decrement = decrement
        self.floor_price = floor_price
        # 成交时记录成交的出价，流拍时保持 None
        self.highest_bid: Bid | None = None

    def join(self, participant: Client) -> None:
        self.participants.append(participant)

    def start(self) -> None:
        # TODO 任务 2：实现荷兰式拍卖
        raise NotImplementedError("TODO 任务 2：DutchAuctionProcess.start() 还没有实现")
