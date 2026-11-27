from abc import ABC
from abc import abstractmethod
from dataclasses import dataclass
from enum import StrEnum

from app.auction.client import Client

type Action = tuple[str, object]


@dataclass
class Bid:
    client: Client
    amount: int


class ActionMessage(StrEnum):
    BID = "BID"


class AuctionProcess(ABC):
    MESSAGE_STARTED: str = "STARTED"
    MESSAGE_NO_WINNER: str = "NO WINNER"
    MESSAGE_WINNER: str = "WINNER"
    MESSAGE_BID_OVERTAKEN: str = "OVERTAKEN"

    def __init__(self) -> None:
        self.participants: list[Client] = []

    @abstractmethod
    def join(self, participant: Client) -> None:
        raise NotImplementedError

    @abstractmethod
    def start(self) -> None:
        raise NotImplementedError

    def _notify_all(self, message: str, data: object) -> None:
        for participant in self.participants:
            participant.notify(message, data)
