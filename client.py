#!/usr/bin/env python3
"""
UDP Discovery Client
Listens for server "Offer" messages and validates them.
"""

import socket
import struct

# Constants
MAGIC_COOKIE = 0xabcddcba
LISTEN_PORT = 13122
LISTEN_IP = "0.0.0.0"  # Listen on all interfaces
PACKET_SIZE = 1024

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

def main():
    # Create a UDP socket
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    
    # Allow socket reuse (for multiple clients on same machine)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
    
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
                      f"requesting TCP connection on port {offer['port']}")
    except KeyboardInterrupt:
        print("\n[CLIENT] Shutting down...")
    finally:
        sock.close()

if __name__ == "__main__":
    main()
