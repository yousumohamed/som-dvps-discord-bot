/**
 * Represents a playing card in Somali Turub.
 */
export class Card {
  /**
   * @param {string} rank - '2'-'10', 'J', 'Q', 'K', 'A', or 'Joker'
   * @param {string} suit - '♠', '♥', '♦', '♣', or '🃏'
   * @param {boolean} isJoker - Whether this card is a Joker
   * @param {string} id - Unique identifier for the card
   */
  constructor(rank, suit, isJoker = false, id = '') {
    this.rank = rank;
    this.suit = suit;
    this.isJoker = isJoker;
    this.id = id || (isJoker ? `Joker_${rank}` : `${rank}_${suit}`);
  }

  /**
   * Checks if this card matches another card by rank.
   * @param {Card} otherCard 
   * @returns {boolean}
   */
  matchesRank(otherCard) {
    if (!otherCard) return false;
    if (this.isJoker || otherCard.isJoker) return false;
    return this.rank === otherCard.rank;
  }

  /**
   * String representation of the card for display.
   * @returns {string}
   */
  toString() {
    if (this.isJoker) {
      return `🃏 ${this.rank}`;
    }
    return `${this.suit}${this.rank}`;
  }

  /**
   * Detailed label for Discord Select Menus.
   * @returns {string}
   */
  getLabel() {
    if (this.isJoker) {
      return `🃏 ${this.rank} (Wildcard Sweep)`;
    }
    const suitNames = {
      '♠': 'Spades',
      '♥': 'Hearts',
      '♦': 'Diamonds',
      '♣': 'Clubs'
    };
    return `${this.rank} of ${suitNames[this.suit] || this.suit}`;
  }
}
