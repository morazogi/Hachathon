#!/usr/bin/env python3
"""
Blackjack Server - UDP Discovery and TCP Connection Handler
Stage 1: Broadcasts UDP "Offer" messages.
Stage 2: Listens for TCP client requests and handles them concurrently.
"""

import socket
import struct
import time
import threading
from game_logic import BlackjackGame

# Constants for the Offer packet (UDP)
MAGIC_COOKIE = 0xabcddcba
OFFER_TYPE = 0x2
REQUEST_TYPE = 0x3
PAYLOAD_TYPE = 0x4
SERVER_PORT = 2000
SERVER_NAME = "GameServer"
BROADCAST_IP = "255.255.255.255"
BROADCAST_PORT = 13122

# Constants for TCP server
TCP_HOST = "0.0.0.0"
TCP_PORT = SERVER_PORT

# Payload result codes
RESULT_ACTIVE = 0x0
RESULT_TIE = 0x1
RESULT_LOSS = 0x2
RESULT_WIN = 0x3

def create_offer_packet():
    """
    Create the Offer packet with the following structure (39 bytes total):
    - Magic Cookie (4 bytes): 0xabcddcba
    - Message Type (1 byte): 0x2
    - Server Port (2 bytes): 2000
    - Server Name (32 bytes): Padded with null bytes
    
    Struct format: '!IBH32s'
    - ! = network byte order (big-endian)
    - I = unsigned int (4 bytes) for Magic Cookie
    - B = unsigned char (1 byte) for Message Type
    - H = unsigned short (2 bytes) for Server Port
    - 32s = 32-byte string for Server Name
    """
    # Encode server name and pad/truncate to exactly 32 bytes
    name_bytes = SERVER_NAME.encode('utf-8')
    name_padded = name_bytes[:32].ljust(32, b'\x00')
    
    # Pack the packet using network byte order
    packet = struct.pack('!IBH32s', MAGIC_COOKIE, OFFER_TYPE, SERVER_PORT, name_padded)
    return packet

def send_payload(client_socket, result, rank, suit):
    """
    Send a Server-to-Client Payload packet.
    
    Structure: !IBBHB (9 bytes total)
    - Magic Cookie (4 bytes): 0xabcddcba
    - Type (1 byte): 0x4
    - Result (1 byte): 0=Active, 1=Tie, 2=Loss, 3=Win
    - Rank (2 bytes): 1-13 (card rank)
    - Suit (1 byte): 0-3 (card suit)
    """
    packet = struct.pack('!IBBHB', MAGIC_COOKIE, PAYLOAD_TYPE, result, rank, suit)
    client_socket.send(packet)

def receive_player_decision(client_socket):
    """
    Receive a Client-to-Server Payload packet (player decision).
    
    Structure: !IB5s (10 bytes total)
    - Magic Cookie (4 bytes): 0xabcddcba
    - Type (1 byte): 0x4
    - Decision (5 bytes): "Hittt" or "Stand"
    
    Returns:
        "Hit" or "Stand" (normalized)
    """
    packet = client_socket.recv(10)
    if len(packet) < 10:
        return None
    
    try:
        magic_cookie, msg_type, decision_bytes = struct.unpack('!IB5s', packet)
        
        if magic_cookie != MAGIC_COOKIE or msg_type != PAYLOAD_TYPE:
            return None
        
        decision = decision_bytes.decode('utf-8').strip()
        return decision
    except struct.error:
        return None

def handle_client(client_socket, client_address):
    """
    Handle a single TCP client connection.
    Implements the full blackjack game loop.
    """
    print(f"[SERVER] Client connected from {client_address}")
    
    try:
        # Receive the request packet (38 bytes total)
        request_packet = client_socket.recv(1024)
        
        if len(request_packet) < 38:
            print(f"[SERVER] Invalid request packet size from {client_address}: {len(request_packet)} bytes")
            return
        
        # Unpack the Request packet: Magic Cookie (4), Type (1), NumRounds (1), TeamName (32)
        # Struct format: '!IBB32s'
        magic_cookie, msg_type, num_rounds, team_name_bytes = struct.unpack('!IBB32s', request_packet[:38])
        
        # Validate Magic Cookie
        if magic_cookie != MAGIC_COOKIE:
            print(f"[SERVER] Invalid Magic Cookie from {client_address}: {hex(magic_cookie)}")
            return
        
        # Validate Message Type (should be 0x3 for Request)
        if msg_type != REQUEST_TYPE:
            print(f"[SERVER] Invalid Message Type from {client_address}: {hex(msg_type)}")
            return
        
        # Decode team name and strip null bytes
        team_name = team_name_bytes.decode('utf-8').rstrip('\x00')
        
        print(f"[SERVER] Player {team_name} connected, wants to play {num_rounds} rounds")
        print(f"[SERVER] Starting game with {team_name}...\n")
        
        # ============================================================
        # MAIN GAME LOOP - Play for num_rounds
        # ============================================================
        for round_num in range(1, num_rounds + 1):
            print(f"[SERVER] === Round {round_num}/{num_rounds} ===")
            
            # Create fresh deck and shuffle
            game = BlackjackGame()
            
            # Initialize hands
            player_hand = []
            dealer_hand = []
            
            # INITIAL DEAL
            print(f"[SERVER] Initial deal...")
            
            # Player gets 2 cards
            player_card_1 = game.draw_card()
            player_hand.append(player_card_1)
            send_payload(client_socket, RESULT_ACTIVE, player_card_1[0], player_card_1[1])
            print(f"[SERVER] Player dealt: {BlackjackGame.get_card_name(player_card_1[0], player_card_1[1])}")
            
            player_card_2 = game.draw_card()
            player_hand.append(player_card_2)
            send_payload(client_socket, RESULT_ACTIVE, player_card_2[0], player_card_2[1])
            print(f"[SERVER] Player dealt: {BlackjackGame.get_card_name(player_card_2[0], player_card_2[1])}")
            print(f"[SERVER] Player hand value: {game.calculate_hand_value(player_hand)}")
            
            # Dealer gets 2 cards (first is visible, second is hidden)
            dealer_card_1 = game.draw_card()
            dealer_hand.append(dealer_card_1)
            send_payload(client_socket, RESULT_ACTIVE, dealer_card_1[0], dealer_card_1[1])
            print(f"[SERVER] Dealer dealt (visible): {BlackjackGame.get_card_name(dealer_card_1[0], dealer_card_1[1])}")
            
            dealer_card_2 = game.draw_card()
            dealer_hand.append(dealer_card_2)
            # Don't send yet - this is hidden
            print(f"[SERVER] Dealer dealt (hidden): {BlackjackGame.get_card_name(dealer_card_2[0], dealer_card_2[1])}")
            
            # PLAYER TURN
            print(f"[SERVER] Player's turn...")
            player_busted = False
            
            while True:
                # Wait for player decision
                decision = receive_player_decision(client_socket)
                
                if decision is None:
                    print(f"[SERVER] Error receiving player decision from {client_address}")
                    return
                
                print(f"[SERVER] Player chose: {decision}")
                
                if decision == "Stand":
                    break
                elif decision == "Hittt" or decision == "Hit":
                    # Draw a card for the player
                    new_card = game.draw_card()
                    player_hand.append(new_card)
                    
                    player_value = game.calculate_hand_value(player_hand)
                    print(f"[SERVER] Player dealt: {BlackjackGame.get_card_name(new_card[0], new_card[1])}")
                    print(f"[SERVER] Player hand value: {player_value}")
                    
                    # Check for bust - EARLY SHORT-CIRCUIT
                    # If player busts, send the bust card with Loss result and end round immediately
                    if player_value > 21:
                        print(f"[SERVER] Player BUSTED!")
                        # Send single combined payload: the bust card + Loss result
                        send_payload(client_socket, RESULT_LOSS, new_card[0], new_card[1])
                        player_busted = True
                        break
                    else:
                        # Player didn't bust - send Active result with the new card
                        send_payload(client_socket, RESULT_ACTIVE, new_card[0], new_card[1])
                else:
                    print(f"[SERVER] Invalid decision: {decision}")
            
            # DEALER TURN (only if player didn't bust)
            if not player_busted:
                print(f"[SERVER] Dealer's turn...")
                
                # Reveal the dealer's hidden card
                send_payload(client_socket, RESULT_ACTIVE, dealer_card_2[0], dealer_card_2[1])
                print(f"[SERVER] Dealer revealed: {BlackjackGame.get_card_name(dealer_card_2[0], dealer_card_2[1])}")
                print(f"[SERVER] Dealer hand value: {game.calculate_hand_value(dealer_hand)}")
                
                # Dealer draws until 17 or higher
                while game.calculate_hand_value(dealer_hand) < 17:
                    new_card = game.draw_card()
                    dealer_hand.append(new_card)
                    send_payload(client_socket, RESULT_ACTIVE, new_card[0], new_card[1])
                    print(f"[SERVER] Dealer dealt: {BlackjackGame.get_card_name(new_card[0], new_card[1])}")
                    print(f"[SERVER] Dealer hand value: {game.calculate_hand_value(dealer_hand)}")
                
                # Determine winner
                result = game.check_winner(player_hand, dealer_hand)
                print(f"[SERVER] Round result: {result}")
                
                # Send final result
                if result == "Player Wins":
                    send_payload(client_socket, RESULT_WIN, 0, 0)
                elif result == "Dealer Wins":
                    send_payload(client_socket, RESULT_LOSS, 0, 0)
                else:  # Tie
                    send_payload(client_socket, RESULT_TIE, 0, 0)
            
            print(f"[SERVER] End of round {round_num}\n")
        
        print(f"[SERVER] Game finished for {team_name}")
        
    except struct.error as e:
        print(f"[SERVER] Error unpacking request from {client_address}: {e}")
    except Exception as e:
        print(f"[SERVER] Error handling client {client_address}: {e}")
    finally:
        client_socket.close()
        print(f"[SERVER] Client {client_address} disconnected")


def broadcast_offers():
    """
    Continuously broadcast UDP Offer packets every 1 second.
    This runs in a separate thread.
    """
    # Create a UDP socket
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    
    # Enable broadcast permissions
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    
    print("[SERVER] Starting UDP Broadcast Server...")
    print(f"[SERVER] Broadcasting to {BROADCAST_IP}:{BROADCAST_PORT}")
    
    try:
        while True:
            packet = create_offer_packet()
            sock.sendto(packet, (BROADCAST_IP, BROADCAST_PORT))
            print(f"[SERVER] Offer sent at {time.strftime('%H:%M:%S')}")
            time.sleep(1)
    except Exception as e:
        print(f"[SERVER] Error in broadcast thread: {e}")
    finally:
        sock.close()

def listen_for_tcp_connections():
    """
    Listen for incoming TCP connections on the specified port.
    When a client connects, spawn a new thread to handle it.
    This runs in the main thread.
    """
    # Create a TCP socket
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    
    # Allow address reuse to avoid "Address already in use" errors
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    
    # Bind and listen
    server_socket.bind((TCP_HOST, TCP_PORT))
    server_socket.listen(5)
    
    print(f"[SERVER] TCP Server listening on port {TCP_PORT}")
    
    try:
        while True:
            # Accept incoming connections
            client_socket, client_address = server_socket.accept()
            
            # Spawn a new thread to handle the client
            client_thread = threading.Thread(
                target=handle_client,
                args=(client_socket, client_address),
                daemon=True
            )
            client_thread.start()
            
    except KeyboardInterrupt:
        print("\n[SERVER] Shutting down TCP server...")
    except Exception as e:
        print(f"[SERVER] Error in TCP server: {e}")
    finally:
        server_socket.close()


def main():
    """
    Main server entry point.
    Starts both UDP broadcast (in a thread) and TCP server (main thread).
    """
    print("[SERVER] ==============================================")
    print("[SERVER] Blackjack Server - UDP Discovery & TCP Handler")
    print("[SERVER] ==============================================\n")
    
    # Start UDP broadcast in a separate thread
    broadcast_thread = threading.Thread(target=broadcast_offers, daemon=True)
    broadcast_thread.start()
    
    # Give the broadcast thread a moment to start
    time.sleep(0.5)
    
    # Start TCP server in the main thread
    listen_for_tcp_connections()

if __name__ == "__main__":
    main()
