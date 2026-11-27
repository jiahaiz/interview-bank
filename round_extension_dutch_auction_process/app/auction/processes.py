from app.auction.client import Client
from app.auction.process import Action
from app.auction.process import ActionMessage
from app.auction.process import AuctionProcess
from app.auction.process import Bid


class RoundsAuctionProcess(AuctionProcess):
    def __init__(self, rounds: int) -> None:
        super().__init__()
        self.bids: list[Bid] = []
        self.highest_bid: Bid | None = None
        self.rounds = rounds

    def join(self, participant: Client) -> None:
        self.participants.append(participant)

    def start(self) -> None:
        self._notify_all(AuctionProcess.MESSAGE_STARTED, {"rounds": self.rounds})
        for _round in range(self.rounds):
            for participant in self.participants:
                for message in participant.act():
                    self._handle_message(message)

        if self.highest_bid is None:
            print("No one won the auction.")
            self._notify_all(AuctionProcess.MESSAGE_NO_WINNER, None)
        else:
            highest_bid: Bid = self.highest_bid
            print(
                f"{highest_bid.client} won the auction. Their winning bid was {highest_bid.amount}"
            )
            self._notify_all(AuctionProcess.MESSAGE_WINNER, self.highest_bid)

    def _handle_message(self, action: Action) -> None:
        match action:
            case (ActionMessage.BID, Bid(client=client, amount=amount)):
                self._bid(client, amount)
            case _:
                print(f"Unhandled action: {action}")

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
