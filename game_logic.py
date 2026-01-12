#!/usr/bin/env python3
"""
Blackjack Game Logic Handler (Pure Logic, No Networking)
Handles deck management, card values, and game rules.
"""

import random


class BlackjackGame:
    """
    Simplified Blackjack game logic.
    
    Card representation:
    - Rank: 1-13 (1=Ace, 2-10=Numbers, 11=Jack, 12=Queen, 13=King)
    - Suit: 0=Hearts, 1=Diamonds, 2=Clubs, 3=Spades
    - Each card is represented as a tuple: (rank, suit)
    """
    
    # Card rank mappings
    RANK_NAMES = {
        1: 'A',   # Ace
        2: '2',   # 2-10 are numeric
        3: '3',
        4: '4',
        5: '5',
        6: '6',
        7: '7',
        8: '8',
        9: '9',
        10: '10',
        11: 'J',  # Jack
        12: 'Q',  # Queen
        13: 'K'   # King
    }
    
    # Suit mappings
    SUIT_NAMES = {
        0: 'Hearts',
        1: 'Diamonds',
        2: 'Clubs',
        3: 'Spades'
    }
    
    def __init__(self):
        """Initialize and shuffle a fresh 52-card deck."""
        self.deck = []
        self._create_deck()
        self.shuffle()
    
    def _create_deck(self):
        """
        Create a standard 52-card deck.
        Deck contains all combinations of rank (1-13) and suit (0-3).
        """
        self.deck = [(rank, suit) for rank in range(1, 14) for suit in range(4)]
    
    def shuffle(self):
        """Shuffle the current deck."""
        random.shuffle(self.deck)
    
    def draw_card(self):
        """
        Draw a card from the deck.
        
        Returns:
            Tuple (rank, suit) or None if deck is empty.
        """
        if self.deck:
            return self.deck.pop()
        return None
    
    def calculate_hand_value(self, hand):
        """
        Calculate the total value of a hand.
        
        Card values:
        - Ace (rank 1): 11 points
        - 2-10: Face value
        - J, Q, K (ranks 11-13): 10 points
        
        Args:
            hand: List of cards, where each card is (rank, suit).
        
        Returns:
            Integer total value of the hand.
        """
        total = 0
        
        for rank, suit in hand:
            if rank == 1:  # Ace
                total += 11
            elif rank >= 11:  # Jack, Queen, King
                total += 10
            else:  # 2-10
                total += rank
        
        return total
    
    def is_bust(self, hand):
        """
        Check if a hand has busted (exceeded 21).
        
        Args:
            hand: List of cards.
        
        Returns:
            True if hand value > 21, False otherwise.
        """
        return self.calculate_hand_value(hand) > 21
    
    def dealer_turn(self, dealer_hand):
        """
        Simulate the dealer's turn.
        The dealer draws cards until their hand value is 17 or higher.
        
        Dealer rules:
        - If sum < 17: Hit (draw another card).
        - If sum >= 17: Stand (stop drawing).
        
        Args:
            dealer_hand: List of cards the dealer currently has.
        
        Returns:
            Final dealer hand after drawing (list of cards).
        """
        hand = dealer_hand.copy()
        
        while self.calculate_hand_value(hand) < 17:
            card = self.draw_card()
            if card is None:
                # Out of cards (shouldn't happen in normal gameplay)
                break
            hand.append(card)
        
        return hand
    
    def check_winner(self, player_hand, dealer_hand):
        """
        Determine the winner of the round.
        
        Win conditions:
        - Player Wins: Player doesn't bust AND (Dealer busts OR Player > Dealer)
        - Dealer Wins: Player busts OR Dealer doesn't bust AND (Dealer >= Player)
        - Tie: Both have same value and neither busted.
        
        Args:
            player_hand: List of cards the player has.
            dealer_hand: List of cards the dealer has.
        
        Returns:
            "Player Wins", "Dealer Wins", or "Tie"
        """
        player_value = self.calculate_hand_value(player_hand)
        dealer_value = self.calculate_hand_value(dealer_hand)
        
        # Check for busts
        player_bust = player_value > 21
        dealer_bust = dealer_value > 21
        
        if player_bust:
            return "Dealer Wins"
        
        if dealer_bust:
            return "Player Wins"
        
        # Compare values
        if player_value > dealer_value:
            return "Player Wins"
        elif dealer_value > player_value:
            return "Dealer Wins"
        else:
            return "Tie"
    
    @staticmethod
    def get_card_name(rank, suit):
        """
        Get a human-readable card name.
        
        Args:
            rank: Card rank (1-13).
            suit: Card suit (0-3).
        
        Returns:
            String representation like "Ace of Hearts" or "10 of Spades".
        """
        rank_name = BlackjackGame.RANK_NAMES.get(rank, '?')
        suit_name = BlackjackGame.SUIT_NAMES.get(suit, '?')
        return f"{rank_name} of {suit_name}"
