import { Card } from './Card.js';

/**
 * Represents a standard 54-card deck (52 standard cards + 2 Jokers).
 */
export class Deck {
  constructor() {
    this.cards = [];
    this.resetAndShuffle();
  }

  /**
   * Resets the deck to 54 cards and shuffles them.
   */
  resetAndShuffle() {
    this.cards = [];
    const suits = ['♠', '♥', '♦', '♣'];
    const ranks = ['2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K', 'A'];

    // 52 standard cards
    for (const suit of suits) {
      for (const rank of ranks) {
        this.cards.push(new Card(rank, suit, false, `${rank}_${suit}`));
      }
    }

    // 2 Jokers
    this.cards.push(new Card('Joker 1', '🃏', true, 'Joker_1'));
    this.cards.push(new Card('Joker 2', '🃏', true, 'Joker_2'));

    this.shuffle();
  }

  /**
   * Shuffles the deck using Fisher-Yates algorithm.
   */
  shuffle() {
    for (let i = this.cards.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [this.cards[i], this.cards[j]] = [this.cards[j], this.cards[i]];
    }
  }

  /**
   * Deals a specified number of cards from the top of the deck.
   * @param {number} count 
   * @returns {Card[]}
   */
  deal(count) {
    if (count > this.cards.length) {
      throw new Error(`Cannot deal ${count} cards. Only ${this.cards.length} remaining.`);
    }
    return this.cards.splice(0, count);
  }

  /**
   * Returns remaining card count.
   * @returns {number}
   */
  cardsRemaining() {
    return this.cards.length;
  }

  /**
   * Checks if enough cards remain for a complete deal.
   * @param {number} count 
   * @returns {boolean}
   */
  canDeal(count) {
    return this.cards.length >= count;
  }
}
