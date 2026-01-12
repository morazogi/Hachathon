#!/usr/bin/env python3
"""
UDP Discovery Server
Broadcasts an "Offer" message every 1 second to allow clients to discover the server.
"""

import socket
import struct
import time

# Constants for the Offer packet
MAGIC_COOKIE = 0xabcddcba
MESSAGE_TYPE = 0x2  # 0x2 = Offer
SERVER_PORT = 2000
SERVER_NAME = "GameServer"
BROADCAST_IP = "255.255.255.255"
BROADCAST_PORT = 13122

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
    packet = struct.pack('!IBH32s', MAGIC_COOKIE, MESSAGE_TYPE, SERVER_PORT, name_padded)
    return packet

def main():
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
    except KeyboardInterrupt:
        print("\n[SERVER] Shutting down...")
    finally:
        sock.close()

if __name__ == "__main__":
    main()
