/**
 * Represents a player in a Somali Turub game.
 */
export class Player {
  /**
   * @param {string} id - Discord User ID
   * @param {string} username - Display name or username
   */
  constructor(id, username) {
    this.id = id;
    this.username = username;
    this.hand = [];
    this.capturedCards = [];
    this.jokersUsed = 0;
  }

  /**
   * Checks if player currently has a Joker in their hand.
   * @returns {boolean}
   */
  hasJoker() {
    return this.hand.some(card => card.isJoker);
  }

  /**
   * Gets the Joker card from hand if present.
   * @returns {Card|null}
   */
  getJokerCard() {
    return this.hand.find(card => card.isJoker) || null;
  }

  /**
   * Removes a card from hand by ID and returns it.
   * @param {string} cardId 
   * @returns {Card|null}
   */
  removeCardById(cardId) {
    const index = this.hand.findIndex(card => card.id === cardId);
    if (index === -1) return null;
    return this.hand.splice(index, 1)[0];
  }

  /**
   * Adds cards to the player's captured collection.
   * @param {Card[]} cards 
   */
  addCapturedCards(cards) {
    if (Array.isArray(cards)) {
      this.capturedCards.push(...cards);
    }
  }

  /**
   * Returns count of captured cards.
   * @returns {number}
   */
  getCapturedCount() {
    return this.capturedCards.length;
  }
}
