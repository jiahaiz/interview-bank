from app.auction.client import Client
from app.auction.process import Action
from app.auction.process import ActionMessage
from app.auction.process import AuctionProcess
from app.auction.process import Bid


class AllInClient(Client):
    def __init__(self, amount: int) -> None:
        self.amount: int = amount

    def notify(self, message: str, data: object) -> None:
        pass

    def act(self) -> list[Action]:
        return [(ActionMessage.BID, Bid(self, self.amount))]


class TattlerClient(Client):
    def __init__(self) -> None:
        super().__init__()
        self.rounds: int = 0
        self.winner: Bid | None = None

    def notify(self, message: str, data: object) -> None:
        match (message, data):
            case (AuctionProcess.MESSAGE_STARTED, {"rounds": rounds}):
                print(f"The auction has started and will last {rounds} rounds")

            case (AuctionProcess.MESSAGE_BID_OVERTAKEN, Bid()):
                print(f"Bid #{data} has overtaken the last bid")
                self.winner = data

            case (AuctionProcess.MESSAGE_WINNER, Bid()):
                print(f"Bid #{data} has won the auction")

            case (message, _data):
                print(f"Unknown message: {message}")

    def act(self) -> list[Action]:
        self.rounds = self.rounds + 1
        print(f"Round {self.rounds} and the winner is {self.winner}")
        return []


class SniperClient(Client):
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
