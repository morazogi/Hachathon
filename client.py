#!/usr/bin/env python3
"""
Blackjack Client - UDP Discovery and TCP Connection
Stage 1: Listens for server "Offer" messages via UDP.
Stage 2: Connects to the server via TCP and sends a game request.
"""

import socket
import struct
import sys
from game_logic import BlackjackGame

# Constants
MAGIC_COOKIE = 0xabcddcba
OFFER_TYPE = 0x2
REQUEST_TYPE = 0x3
PAYLOAD_TYPE = 0x4
LISTEN_PORT = 13122
LISTEN_IP = "0.0.0.0"  # Listen on all interfaces
PACKET_SIZE = 1024
TEAM_NAME = "MyTeam"
DEFAULT_ROUNDS = 3

# Payload result codes
RESULT_ACTIVE = 0x0
RESULT_TIE = 0x1
RESULT_LOSS = 0x2
RESULT_WIN = 0x3

def validate_and_parse_offer(packet, sender_ip):
    """
    Validate and parse the Offer packet.
    
    Expected structure (39 bytes total):
    - Magic Cookie (4 bytes): 0xabcddcba
    - Message Type (1 byte): 0x2
    - Server Port (2 bytes): TCP port
    - Server Name (32 bytes): Server name string
    
    Struct format: '!IBH32s'
    - ! = network byte order (big-endian)
    - I = unsigned int (4 bytes) for Magic Cookie
    - B = unsigned char (1 byte) for Message Type
    - H = unsigned short (2 bytes) for Server Port
    - 32s = 32-byte string for Server Name
    """
    if len(packet) < 39:
        print(f"[CLIENT] Invalid packet size from {sender_ip}: {len(packet)} bytes")
        return None
    
    try:
        # Unpack the packet using network byte order
        magic_cookie, msg_type, server_port, name_bytes = struct.unpack('!IBH32s', packet[:39])
        
        # Validate Magic Cookie
        if magic_cookie != MAGIC_COOKIE:
            print(f"[CLIENT] Invalid Magic Cookie from {sender_ip}: {hex(magic_cookie)}")
            return None
        
        # Validate Message Type (should be 0x2 for Offer)
        if msg_type != OFFER_TYPE:
            print(f"[CLIENT] Invalid Message Type from {sender_ip}: {hex(msg_type)}")
            return None
        
        # Decode server name and strip null bytes
        server_name = name_bytes.decode('utf-8').rstrip('\x00')
        
        return {
            'name': server_name,
            'ip': sender_ip,
            'port': server_port
        }
    except struct.error as e:
        print(f"[CLIENT] Error unpacking packet from {sender_ip}: {e}")
        return None

def send_player_decision(tcp_socket, decision):
    """
    Send a Client-to-Server Payload packet (player decision).
    
    Structure: !IB5s (10 bytes total)
    - Magic Cookie (4 bytes): 0xabcddcba
    - Type (1 byte): 0x4
    - Decision (5 bytes): "Hittt" or "Stand"
    """
    # Pad decision to 5 bytes
    decision_padded = decision.encode('utf-8')[:5].ljust(5, b'\x00')
    packet = struct.pack('!IB5s', MAGIC_COOKIE, PAYLOAD_TYPE, decision_padded)
    tcp_socket.send(packet)

def receive_server_payload(tcp_socket):
    """
    Receive a Server-to-Client Payload packet.
    
    Structure: !IBBHB (9 bytes total)
    - Magic Cookie (4 bytes): 0xabcddcba
    - Type (1 byte): 0x4
    - Result (1 byte): 0=Active, 1=Tie, 2=Loss, 3=Win
    - Rank (2 bytes): 1-13 (card rank)
    - Suit (1 byte): 0-3 (card suit)
    
    Returns:
        Tuple (result, rank, suit) or None on error
    """
    packet = tcp_socket.recv(9)
    if len(packet) < 9:
        return None
    
    try:
        magic_cookie, msg_type, result, rank, suit = struct.unpack('!IBBHB', packet)
        
        if magic_cookie != MAGIC_COOKIE or msg_type != PAYLOAD_TYPE:
            return None
        
        return (result, rank, suit)
    except struct.error:
        return None

def create_request_packet(num_rounds, team_name):
    """
    Create the Request packet with the following structure (38 bytes total):
    - Magic Cookie (4 bytes): 0xabcddcba
    - Message Type (1 byte): 0x3
    - Number of Rounds (1 byte): number of rounds to play
    - Team Name (32 bytes): Padded with null bytes
    
    Struct format: '!IBB32s'
    - ! = network byte order (big-endian)
    - I = unsigned int (4 bytes) for Magic Cookie
    - B = unsigned char (1 byte) for Message Type
    - B = unsigned char (1 byte) for Number of Rounds
    - 32s = 32-byte string for Team Name
    """
    # Encode team name and pad/truncate to exactly 32 bytes
    name_bytes = team_name.encode('utf-8')
    name_padded = name_bytes[:32].ljust(32, b'\x00')
    
    # Pack the packet using network byte order
    packet = struct.pack('!IBB32s', MAGIC_COOKIE, REQUEST_TYPE, num_rounds, name_padded)
    return packet

def connect_to_server(server_ip, server_port, num_rounds):
    """
    Connect to the server via TCP and play the blackjack game.
    """
    try:
        # Create a TCP socket
        tcp_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        
        print(f"[CLIENT] Connecting to server at {server_ip}:{server_port}...")
        tcp_socket.connect((server_ip, server_port))
        print(f"[CLIENT] Connected to server!")
        
        # Create and send the Request packet
        request_packet = create_request_packet(num_rounds, TEAM_NAME)
        tcp_socket.send(request_packet)
        print(f"[CLIENT] Request packet sent ({TEAM_NAME}, {num_rounds} rounds)\n")
        
        # ============================================================
        # GAME LOOP - Play rounds
        # ============================================================
        wins = 0
        losses = 0
        ties = 0
        
        for round_num in range(1, num_rounds + 1):
            print(f"[CLIENT] === Round {round_num}/{num_rounds} ===")
            
            player_hand = []
            cards_received = 0  # Track cards in initial deal burst
            has_stood = False
            round_over = False
            
            # Game loop - receive cards and make decisions
            while not round_over:
                # Receive payload from server
                payload = receive_server_payload(tcp_socket)
                
                if payload is None:
                    print("[CLIENT] Error receiving payload from server")
                    return
                
                result, rank, suit = payload
                
                # ============================================================
                # HANDLE INITIAL BURST (3 cards): P1, P2, D1 (Dealer visible)
                # ============================================================
                if result == RESULT_ACTIVE and cards_received < 3:
                    card_name = BlackjackGame.get_card_name(rank, suit)
                    
                    if cards_received == 0:
                        # First card - Player's first card
                        print(f"[CLIENT] Your 1st Card: {card_name}")
                        player_hand.append((rank, suit))
                        cards_received += 1
                        continue  # Don't ask for input yet!
                    
                    elif cards_received == 1:
                        # Second card - Player's second card
                        print(f"[CLIENT] Your 2nd Card: {card_name}")
                        player_hand.append((rank, suit))
                        cards_received += 1
                        continue  # Don't ask for input yet!
                    
                    elif cards_received == 2:
                        # Third card - Dealer's visible card (DO NOT add to player hand)
                        print(f"[CLIENT] Dealer's Card: {card_name}")
                        cards_received += 1
                        # Now we can ask for input, so fall through
                
                # ============================================================
                # HANDLE GAME PLAY & RESULTS
                # ============================================================
                
                if result == RESULT_ACTIVE:
                    # Check phase: Are we still in initial burst, player's turn, or dealer's turn?
                    if cards_received < 3:
                        # Should not reach here (handled above with continue)
                        pass
                    elif not has_stood:
                        # PLAYER'S TURN
                        # Check if this is a card from a Hit response (after initial burst)
                        if cards_received > 3:
                            # This is a hit response card - add it to hand
                            player_hand.append((rank, suit))
                            card_name = BlackjackGame.get_card_name(rank, suit)
                            print(f"[CLIENT] You drew: {card_name}")
                        
                        # Calculate and ask for decision
                        player_value = BlackjackGame().calculate_hand_value(player_hand) if player_hand else 0
                        print(f"[CLIENT] Your hand value: {player_value}")
                        
                        # Prompt for decision
                        decision = input("[CLIENT] Hit or Stand? (enter 'Hit' or 'Stand'): ").strip()
                        
                        if decision.lower() == "hit":
                            send_player_decision(tcp_socket, "Hittt")
                            cards_received += 1
                        elif decision.lower() == "stand":
                            send_player_decision(tcp_socket, "Stand")
                            has_stood = True
                        else:
                            print("[CLIENT] Invalid input. Sending 'Stand'.")
                            send_player_decision(tcp_socket, "Stand")
                            has_stood = True
                    else:
                        # DEALER'S TURN: Just print the card (player has already stood)
                        card_name = BlackjackGame.get_card_name(rank, suit)
                        print(f"[CLIENT] Dealer dealt: {card_name}")
                
                # Handle round results
                elif result == RESULT_WIN:
                    print("[CLIENT] *** YOU WIN! ***")
                    wins += 1
                    round_over = True
                
                elif result == RESULT_LOSS:
                    # Check if card data is present (bust scenario)
                    if rank != 0 or suit != 0:
                        card_name = BlackjackGame.get_card_name(rank, suit)
                        print(f"[CLIENT] You drew: {card_name}")
                    print("[CLIENT] *** YOU LOST! ***")
                    losses += 1
                    round_over = True
                
                elif result == RESULT_TIE:
                    print("[CLIENT] *** TIE! ***")
                    ties += 1
                    round_over = True
            
            print(f"[CLIENT] End of round {round_num}\n")
        
        # Print final statistics
        print(f"[CLIENT] ==============================================")
        print(f"[CLIENT] Finished playing {num_rounds} rounds")
        total_games = wins + losses + ties
        if total_games > 0:
            win_rate = (wins / total_games) * 100
            print(f"[CLIENT] Wins: {wins}, Losses: {losses}, Ties: {ties}")
            print(f"[CLIENT] Win Rate: {win_rate:.1f}%")
        print(f"[CLIENT] ==============================================\n")
        
        tcp_socket.close()
        
    except ConnectionRefusedError:
        print(f"[CLIENT] Failed to connect to {server_ip}:{server_port}")
    except Exception as e:
        print(f"[CLIENT] Error during TCP connection: {e}")

def listen_for_offers():
    """
    Listen for UDP Offer packets until one is received.
    When a valid offer is received, connect to that server via TCP.
    """
    # Create a UDP socket
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    
    # Allow socket reuse for multiple clients on same machine
    # SO_REUSEPORT is Linux/BSD; on Windows use SO_REUSEADDR
    if hasattr(socket, 'SO_REUSEPORT'):
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
    else:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    
    # Bind to the broadcast port
    sock.bind((LISTEN_IP, LISTEN_PORT))
    
    print(f"[CLIENT] Listening for offers on port {LISTEN_PORT}...")
    print("[CLIENT] Waiting for server broadcasts...\n")
    
    try:
        while True:
            # Receive packet
            packet, (sender_ip, sender_port) = sock.recvfrom(PACKET_SIZE)
            
            # Validate and parse the offer
            offer = validate_and_parse_offer(packet, sender_ip)
            
            if offer:
                print(f"[CLIENT] Received offer from {offer['name']} at address {offer['ip']}, "
                      f"requesting TCP connection on port {offer['port']}\n")
                
                # Close the UDP socket since we found a server
                sock.close()
                
                # Ask user for number of rounds (or use default)
                try:
                    num_rounds = int(input("[CLIENT] How many rounds do you want to play? (default: 3): ") or DEFAULT_ROUNDS)
                except ValueError:
                    num_rounds = DEFAULT_ROUNDS
                    print(f"[CLIENT] Invalid input, using default: {DEFAULT_ROUNDS}")
                
                # Connect to the server via TCP
                connect_to_server(offer['ip'], offer['port'], num_rounds)
                return
                
    except KeyboardInterrupt:
        print("\n[CLIENT] Shutting down...")
    finally:
        sock.close()


def main():
    """
    Main client entry point.
    Stage 1: Listens for UDP offers.
    Stage 2: Connects to server via TCP and sends request.
    """
    print("[CLIENT] ==============================================")
    print("[CLIENT] Blackjack Client - UDP Discovery & TCP Connect")
    print("[CLIENT] ==============================================\n")
    
    # Listen for offers and connect when one is found
    listen_for_offers()

if __name__ == "__main__":
    main()
