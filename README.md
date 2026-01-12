# Blackjack Server-Client Game

A complete network-based implementation of simplified Blackjack using **UDP Discovery** and **TCP Game Protocol** in Python 3. This is a production-ready networking assignment demonstrating multi-threading, packet serialization, and protocol synchronization.

## Overview

This project implements a full-stack blackjack gaming system where:
- **Server** broadcasts itself via UDP, accepts TCP connections, and manages game logic
- **Client** discovers servers via UDP broadcast, connects via TCP, and plays multiple rounds
- **Game Logic** handles deck management, hand evaluation, and dealer AI
- **Protocol** uses binary packet formats with network byte order (Big Endian) serialization

## Features

✅ **UDP Discovery Phase**
- Server broadcasts "Offer" packets every 1 second on port 13122
- Client listens for offers and connects to discovered server
- Automatic network interface detection (supports broadcast addresses)

✅ **TCP Connection Phase**
- Client sends "Request" packet with team name and round count
- Server spawns a thread per client for concurrent gameplay
- Persistent TCP connection throughout game session

✅ **Full Game Loop**
- Initial deal (2 cards to player, 2 to dealer, 1 hidden)
- Player turn with Hit/Stand decisions
- Dealer turn (draws until 17+)
- Winner determination with proper bust handling
- Multiple rounds per session with statistics

✅ **Protocol Compliance**
- Binary packet serialization using `struct` module
- Network byte order (Big Endian, `!` format specifier)
- Payload packets (9 bytes server→client, 10 bytes client→server)
- Proper result codes: Active (0x0), Tie (0x1), Loss (0x2), Win (0x3)

✅ **Synchronization & Error Handling**
- TCP stream buffering with exact byte-count reads
- Initial "burst" protocol handling (3 cards sent sequentially)
- Proper state tracking to avoid ping-pong desynchronization
- Early bust short-circuit (house edge compliance)

## Architecture

### File Structure

```
Hachathon/
├── server.py          # UDP broadcast + TCP game handler
├── client.py          # UDP discovery + TCP game client
├── game_logic.py      # Pure blackjack logic (no networking)
└── README.md          # This file
```

### Network Stack

```
┌─────────────────────────────────────────────┐
│           UDP Discovery (Port 13122)         │
│  Server broadcasts Offer every 1 second      │
│  Client listens and connects to first offer  │
└──────────────────┬──────────────────────────┘
                   │
┌──────────────────▼──────────────────────────┐
│           TCP Game (Port 2000)              │
│  Client sends Request packet                 │
│  Server spawns thread, runs game loop        │
│  Payload packets exchange cards + decisions  │
└─────────────────────────────────────────────┘
```

## Game Rules (Simplified Blackjack)

- **Card Values:** 2-10 (face value), J/Q/K (10), A (11)
- **Deck:** Standard 52 cards, shuffled before each round
- **Player Turn:** Can Hit or Stand. Bust (>21) = instant loss
- **Dealer Turn:** Must draw until sum ≥ 17
- **Winner:** Player wins if dealer busts or player sum > dealer sum
- **Tie:** Equal sums = tie (neither wins nor loses)
- **House Edge:** Player busts → loss, even if dealer would bust too

## Installation & Setup

### Requirements
- Python 3.x
- Standard library only (`socket`, `struct`, `time`, `threading`, `random`)

### Running the Server

```bash
python server.py
```

**Output:**
```
[SERVER] ==============================================
[SERVER] Blackjack Server - UDP Discovery & TCP Handler
[SERVER] ==============================================

[SERVER] Starting UDP Broadcast Server...
[SERVER] Broadcasting to 255.255.255.255:13122
[SERVER] TCP Server listening on port 2000
[SERVER] Offer sent at HH:MM:SS
```

### Running the Client

```bash
python client.py
```

**Output:**
```
[CLIENT] Listening for offers on port 13122...
[CLIENT] Waiting for server broadcasts...

[CLIENT] Received offer from GameServer at address 192.168.x.x, requesting TCP connection on port 2000
[CLIENT] How many rounds do you want to play? (default: 3): 3
[CLIENT] Connected to server!
[CLIENT] Request packet sent (MyTeam, 3 rounds)

[CLIENT] === Round 1/3 ===
[CLIENT] Your 1st Card: K of Hearts
[CLIENT] Your 2nd Card: 5 of Diamonds
[CLIENT] Dealer's Card: 7 of Clubs
[CLIENT] Your hand value: 15
[CLIENT] Hit or Stand? (enter 'Hit' or 'Stand'): stand
```

## Packet Formats

### UDP Offer Packet (Server → Client)

**Structure:** 39 bytes total

```
Offset  Size  Field           Description
──────────────────────────────────────────
0       4     Magic Cookie    0xabcddcba
4       1     Message Type    0x2 (Offer)
5       2     Server Port     TCP listening port (e.g., 2000)
7       32    Server Name     Null-padded team name
```

**Struct format:** `!IBH32s`

### TCP Request Packet (Client → Server)

**Structure:** 38 bytes total

```
Offset  Size  Field           Description
──────────────────────────────────────────
0       4     Magic Cookie    0xabcddcba
4       1     Message Type    0x3 (Request)
5       1     Num Rounds      Number of rounds to play
6       32    Team Name       Null-padded team name
```

**Struct format:** `!IBB32s`

### TCP Payload Packet (Server → Client)

**Structure:** 9 bytes total

```
Offset  Size  Field           Description
──────────────────────────────────────────
0       4     Magic Cookie    0xabcddcba
4       1     Message Type    0x4 (Payload)
5       1     Result          0=Active, 1=Tie, 2=Loss, 3=Win
6       2     Rank            1-13 (card rank)
8       1     Suit            0=Hearts, 1=Diamonds, 2=Clubs, 3=Spades
```

**Struct format:** `!IBBHB`

### TCP Payload Packet (Client → Server)

**Structure:** 10 bytes total

```
Offset  Size  Field           Description
──────────────────────────────────────────
0       4     Magic Cookie    0xabcddcba
4       1     Message Type    0x4 (Payload)
5       5     Decision        "Hittt" or "Stand" (null-padded)
```

**Struct format:** `!IB5s`

## Game Flow

### Server Side (per client connection)

1. **Handshake:** Receive Request packet, validate magic cookie and type
2. **For each round:**
   - Initialize fresh deck and shuffle
   - Deal 2 cards to player (send each via Payload)
   - Deal 2 cards to dealer (1 visible, 1 hidden; send visible)
   - **Player Turn:** Receive Hit/Stand, draw cards, check bust
   - **Dealer Turn:** Reveal hidden card, draw until 17+
   - Calculate winner, send final result packet
3. **Cleanup:** Close TCP connection

### Client Side

1. **Discovery:** Listen for UDP offers on port 13122
2. **Connection:** Send Request packet with team name and round count
3. **For each round:**
   - Receive initial 3 cards (P1, P2, D1) without prompting
   - Loop: Prompt for Hit/Stand, receive response
   - Display dealer cards during dealer turn
   - Display round result
4. **Summary:** Print win rate and disconnect

## Technical Details

### Key Design Decisions

**Binary Protocol**
- Uses `struct.pack()`/`unpack()` for all serialization
- Network byte order (Big Endian) ensures cross-platform compatibility
- Magic cookie (0xabcddcba) prevents protocol version mismatches

**Multi-threading**
- Server spawns daemon thread per client (no blocking)
- UDP broadcast runs in separate thread from TCP server
- Thread-safe socket operations (Python GIL handles mutual exclusion)

**Burst Protocol Handling**
- Initial deal sends 3 packets in rapid succession (P1, P2, D1)
- Client must consume burst before prompting user
- Prevents TCP stream desynchronization and buffering issues

**Early Bust Short-Circuit**
- Player bust sends combined packet (bust card + Loss result)
- Server stops immediately, skips dealer logic
- Ensures proper "house edge" and prevents double-bust ties

### Card Representation

Cards internally stored as tuples: `(rank, suit)`
- **Rank:** 1-13 (1=Ace, 2-10=Numbers, 11=Jack, 12=Queen, 13=King)
- **Suit:** 0-3 (0=Hearts, 1=Diamonds, 2=Clubs, 3=Spades)
- Easily serialized as 2-byte rank + 1-byte suit in packets

## Concurrency & Error Handling

### Race Condition Prevention

- **TCP Burst Handling:** Tracks `cards_received` counter to distinguish initial deal from mid-game hits
- **State Machine:** Uses `has_stood` flag to prevent duplicate input prompts
- **Packet Validation:** Every packet validated for magic cookie and type

### Graceful Degradation

- **Connection Loss:** Client prints error and exits gracefully
- **Malformed Packets:** Server logs invalid packets, continues serving other clients
- **Timeout Handling:** No busy-waiting; uses blocking socket calls
- **Socket Reuse:** `SO_REUSEADDR` on server, fallback to `SO_REUSEADDR` on client for Windows compatibility

## Example Game Session

### Terminal 1 (Server)
```
[SERVER] === Round 1/3 ===
[SERVER] Initial deal...
[SERVER] Player dealt: K of Hearts
[SERVER] Player dealt: 5 of Diamonds
[SERVER] Player hand value: 15
[SERVER] Dealer dealt (visible): 7 of Clubs
[SERVER] Dealer dealt (hidden): Q of Spades
[SERVER] Player's turn...
[SERVER] Player chose: Stand
[SERVER] Dealer's turn...
[SERVER] Dealer revealed: Q of Spades
[SERVER] Dealer hand value: 17
[SERVER] Round result: Dealer Wins
[SERVER] End of round 1
```

### Terminal 2 (Client)
```
[CLIENT] === Round 1/3 ===
[CLIENT] Your 1st Card: K of Hearts
[CLIENT] Your 2nd Card: 5 of Diamonds
[CLIENT] Dealer's Card: 7 of Clubs
[CLIENT] Your hand value: 15
[CLIENT] Hit or Stand? (enter 'Hit' or 'Stand'): stand
[CLIENT] Dealer dealt: Q of Spades
[CLIENT] *** YOU LOST! ***
[CLIENT] End of round 1
```

## Testing & Validation

### Single-Machine Testing
```bash
# Terminal 1
python server.py

# Terminal 2+
python client.py
```

### Multi-Machine Testing
- Ensure both machines are on same network
- Server broadcasts to 255.255.255.255 (network-specific)
- Client discovers any server broadcasting on port 13122

### Common Issues & Solutions

| Issue | Cause | Solution |
|-------|-------|----------|
| "Address already in use" | Port 2000 occupied | Change `TCP_PORT` or restart system |
| Client can't find server | Different broadcast domain | Ensure machines on same subnet |
| Double input prompt | Old protocol version | Pull latest code, restart both |
| "Phantom hits" buffered | TCP burst not handled | Ensure `cards_received` tracking |
| Connection reset (10053) | Desynchronization | Check initial burst handling |

## Code Quality

- **Comments:** Every function and struct format documented
- **Constants:** All magic numbers defined at module level
- **Error Handling:** Try-except blocks on all network I/O
- **Readability:** Clear variable names, logical flow, minimal nesting
- **Modularity:** Game logic separated from networking code

## Future Enhancements

- [ ] Support for betting and split hands
- [ ] Ace value flexibility (1 or 11 based on context)
- [ ] Player statistics persistence (JSON/database)
- [ ] GUI client (tkinter)
- [ ] TLS/SSL encryption
- [ ] Leaderboard server
- [ ] Chat between players

## Assignment Details

**Course:** "Intro to Networks 2025 Hackathon"
**Due:** January 14, 2026
**Language:** Python 3.x
**Libraries:** `socket`, `struct`, `time`, `threading`, `random` (standard library only)

## Author Notes

This implementation prioritizes:
1. **Protocol Compliance:** Strict adherence to assignment specification
2. **Robustness:** Proper error handling and edge case management
3. **Performance:** Non-blocking, multi-threaded architecture
4. **Clarity:** Well-commented code suitable for code review

The most critical debugging insight: **The burst protocol mismatch** caused the initial desynchronization. Always count packets carefully when protocol sends multiple items sequentially!

---

**Version:** 1.0  
**Last Updated:** January 12, 2026  
**Status:** Production Ready ✓
