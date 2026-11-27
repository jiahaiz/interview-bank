# Round-length Extension

RoundsAuctionProcess has a fixed number of rounds that it runs before the auction winner is pulled. However, if clients are bidding against each other, this may lead to the auction ending before clients reach the maximum amount that they are willing to bid.

Update RoundsAuctionProcess to support two kinds of auctions:
- Sudden Death: the existing system, where the total number of rounds are fixed
- Extending: takes 2 additional arguments: threshold and round_extension, where if the number of remaining rounds is below the threshold and a client bids, then the rounds remaining are extended by round_extension

---

# Dutch Auction Process

RoundsAuctionProcess is an ascending-price auction. We would like to implement a descending-price auction called a Dutch Auction. The price starts at a given value and decreases every round by a given amount. When the first client accepts a round's price (or the auction reaches a given floor price without a bid), the auction ends.
