import { Deck } from './Deck.js';
import { Player } from './Player.js';
import { ScoringSystem } from './ScoringSystem.js';

export const GameState = {
  LOBBY: 'LOBBY',
  IN_PROGRESS: 'IN_PROGRESS',
  ENDED: 'ENDED'
};

/**
 * Manages the state and rules of a single Somali Turub game.
 */
export class TurubGame {
  /**
   * @param {string} channelId - Discord channel ID where game is running
   * @param {string} hostId - Discord User ID of host
   * @param {string} hostUsername - Display name of host
   * @param {Object} scoringConfig - Optional custom scoring rules
   */
  constructor(channelId, hostId, hostUsername, scoringConfig = {}) {
    this.channelId = channelId;
    this.hostId = hostId;
    this.state = GameState.LOBBY;
    this.players = [];
    this.badda = [];
    this.deck = new Deck();
    this.currentTurnIndex = 0;
    this.roundNumber = 1;
    this.scoringSystem = new ScoringSystem(scoringConfig);

    // Automatically add host as player 1
    this.addPlayer(hostId, hostUsername);
  }

  /**
   * Add a player to the game lobby.
   * @param {string} id - Discord User ID
   * @param {string} username - Display name
   * @returns {{ success: boolean, message: string }}
   */
  addPlayer(id, username) {
    if (this.state !== GameState.LOBBY) {
      return { success: false, message: 'Game has already started. New players cannot join.' };
    }
    if (this.players.length >= 4) {
      return { success: false, message: 'Game lobby is full (Maximum 4 players).' };
    }
    if (this.players.some(p => p.id === id)) {
      return { success: false, message: 'You have already joined this game.' };
    }

    const player = new Player(id, username);
    this.players.push(player);
    return { success: true, message: `${username} joined the game! (${this.players.length}/4 players)` };
  }

  /**
   * Remove a player from lobby or game.
   * @param {string} id 
   * @returns {{ success: boolean, message: string }}
   */
  removePlayer(id) {
    const index = this.players.findIndex(p => p.id === id);
    if (index === -1) {
      return { success: false, message: 'Player is not in this game.' };
    }

    const removed = this.players.splice(index, 1)[0];
    if (this.state === GameState.LOBBY) {
      if (this.players.length === 0) {
        this.state = GameState.ENDED;
      } else if (removed.id === this.hostId) {
        this.hostId = this.players[0].id;
      }
      return { success: true, message: `${removed.username} left the lobby.` };
    }

    // If game in progress and remaining players < 2, end game
    if (this.players.length < 2) {
      this.state = GameState.ENDED;
      return { success: true, message: `${removed.username} left. Not enough players to continue. Game ended.` };
    }

    if (this.currentTurnIndex >= this.players.length) {
      this.currentTurnIndex = 0;
    }
    return { success: true, message: `${removed.username} left the game.` };
  }

  /**
   * Starts the game.
   * @param {string} requesterId - Discord User ID of person starting
   * @returns {{ success: boolean, message: string }}
   */
  startGame(requesterId) {
    if (requesterId !== this.hostId) {
      return { success: false, message: 'Only the game host can start the game.' };
    }
    if (this.state !== GameState.LOBBY) {
      return { success: false, message: 'Game has already started or ended.' };
    }

    // Exact rule: Minimum 2 players, Maximum 4 players. 1 player cannot start.
    if (this.players.length < 2) {
      return { success: false, message: 'At least 2 players are required to start the game.' };
    }

    this.state = GameState.IN_PROGRESS;
    this.deck.resetAndShuffle();
    this.roundNumber = 1;
    this.currentTurnIndex = 0;

    // Deal 4 cards to each player
    for (const player of this.players) {
      player.hand = this.deck.deal(4);
    }

    // Put 4 cards face-up in Badda
    this.badda = this.deck.deal(4);

    return {
      success: true,
      message: `Game started with ${this.players.length} players! 4 cards dealt to each player and 4 cards put in Badda.`
    };
  }

  /**
   * Gets the player whose turn it currently is.
   * @returns {Player}
   */
  getCurrentPlayer() {
    return this.players[this.currentTurnIndex];
  }

  /**
   * Returns matching card options between player's hand and current Badda.
   * @param {Player} player 
   * @returns {Array<{ handCard: Card, baddaCard: Card }>}
   */
  getValidMatches(player) {
    const matches = [];
    for (const handCard of player.hand) {
      if (handCard.isJoker) continue; // Jokers are played via useJoker
      for (const baddaCard of this.badda) {
        if (handCard.matchesRank(baddaCard)) {
          matches.push({ handCard, baddaCard });
        }
      }
    }
    return matches;
  }

  /**
   * Action 1: Player plays a card from hand matching a card in Badda.
   * @param {string} playerId 
   * @param {string} handCardId 
   * @param {string} baddaCardId 
   * @returns {{ success: boolean, message: string }}
   */
  takeCard(playerId, handCardId, baddaCardId) {
    const current = this.getCurrentPlayer();
    if (current.id !== playerId) {
      return { success: false, message: "It's not your turn!" };
    }

    const handCard = current.hand.find(c => c.id === handCardId);
    if (!handCard) {
      return { success: false, message: 'Selected card is not in your hand.' };
    }

    const baddaIndex = this.badda.findIndex(c => c.id === baddaCardId);
    if (baddaIndex === -1) {
      return { success: false, message: 'Selected card is no longer in the Badda.' };
    }
    const baddaCard = this.badda[baddaIndex];

    if (!handCard.matchesRank(baddaCard)) {
      return { success: false, message: `Card ${handCard} does not match rank with ${baddaCard}.` };
    }

    // Execute capture
    current.removeCardById(handCard.id);
    this.badda.splice(baddaIndex, 1);
    current.addCapturedCards([handCard, baddaCard]);

    const actionMsg = `${current.username} played **${handCard}** and captured **${baddaCard}** from Badda!`;
    this._advanceTurn();
    return { success: true, message: actionMsg };
  }

  /**
   * Action 2: Player puts a card from hand into Badda.
   * @param {string} playerId 
   * @param {string} handCardId 
   * @returns {{ success: boolean, message: string }}
   */
  putCard(playerId, handCardId) {
    const current = this.getCurrentPlayer();
    if (current.id !== playerId) {
      return { success: false, message: "It's not your turn!" };
    }

    const handCard = current.hand.find(c => c.id === handCardId);
    if (!handCard) {
      return { success: false, message: 'Selected card is not in your hand.' };
    }

    // Execute put card
    current.removeCardById(handCard.id);
    this.badda.push(handCard);

    const actionMsg = `${current.username} placed **${handCard}** into the Badda.`;
    this._advanceTurn();
    return { success: true, message: actionMsg };
  }

  /**
   * Action 3: Player uses a Joker to capture ALL cards in Badda.
   * @param {string} playerId 
   * @returns {{ success: boolean, message: string }}
   */
  useJoker(playerId) {
    const current = this.getCurrentPlayer();
    if (current.id !== playerId) {
      return { success: false, message: "It's not your turn!" };
    }

    if (!current.hasJoker()) {
      return { success: false, message: 'You do not have a Joker in your hand.' };
    }

    const jokerCard = current.getJokerCard();
    current.removeCardById(jokerCard.id);
    current.jokersUsed++;

    // Capture ALL cards currently in Badda
    const capturedFromBadda = [...this.badda];
    this.badda = [];

    // Joker and captured cards go to player's captured collection
    current.addCapturedCards([jokerCard, ...capturedFromBadda]);

    const count = capturedFromBadda.length;
    const actionMsg = `🃏 **JOKER SWEEP!** ${current.username} played a Joker and captured ALL **${count}** card(s) from Badda!`;

    this._advanceTurn();
    return { success: true, message: actionMsg };
  }

  /**
   * Advances turn and handles deal rounds / game completion.
   */
  _advanceTurn() {
    this.currentTurnIndex = (this.currentTurnIndex + 1) % this.players.length;

    // Check if all players have 0 cards in hand
    const allHandsEmpty = this.players.every(p => p.hand.length === 0);

    if (allHandsEmpty) {
      const cardsNeeded = this.players.length * 4;
      if (this.deck.canDeal(cardsNeeded)) {
        // Start new round deal
        this.roundNumber++;
        for (const player of this.players) {
          player.hand = this.deck.deal(4);
        }
      } else {
        // Deck cannot provide another complete deal -> Game ends
        this.state = GameState.ENDED;
      }
    }
  }

  /**
   * Force end the game.
   * @param {string} requesterId 
   * @param {boolean} isAdmin 
   * @returns {{ success: boolean, message: string }}
   */
  forceEndGame(requesterId, isAdmin = false) {
    if (requesterId !== this.hostId && !isAdmin) {
      return { success: false, message: 'Only the host or an admin can end the game.' };
    }
    this.state = GameState.ENDED;
    return { success: true, message: 'The game has been ended.' };
  }

  /**
   * Returns calculated scores for all players.
   */
  getScores() {
    return this.scoringSystem.calculateScores(this.players);
  }
}
