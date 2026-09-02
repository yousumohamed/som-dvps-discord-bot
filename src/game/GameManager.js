import { TurubGame, GameState } from './TurubGame.js';

/**
 * Manages active Somali Turub games across multiple Discord channels.
 */
export class GameManager {
  constructor() {
    /** @type {Map<string, TurubGame>} */
    this.games = new Map();
  }

  /**
   * Check if a game exists in a channel.
   * @param {string} channelId 
   * @returns {boolean}
   */
  hasGame(channelId) {
    return this.games.has(channelId);
  }

  /**
   * Get game for a channel.
   * @param {string} channelId 
   * @returns {TurubGame|undefined}
   */
  getGame(channelId) {
    return this.games.get(channelId);
  }

  /**
   * Create a new game in a channel.
   * @param {string} channelId 
   * @param {string} hostId 
   * @param {string} hostUsername 
   * @param {Object} scoringConfig 
   * @returns {{ success: boolean, game?: TurubGame, message: string }}
   */
  createGame(channelId, hostId, hostUsername, scoringConfig = {}) {
    const existing = this.games.get(channelId);
    if (existing && existing.state !== GameState.ENDED) {
      return {
        success: false,
        message: 'A game of Somali Turub is already active in this channel! Finish or end it before creating a new one.'
      };
    }

    const game = new TurubGame(channelId, hostId, hostUsername, scoringConfig);
    this.games.set(channelId, game);
    return {
      success: true,
      game,
      message: `🎮 Somali Turub game created by **${hostUsername}**!\nPlayers can join using \`$turub join\` or \`/turub join\`.`
    };
  }

  /**
   * Remove game from channel.
   * @param {string} channelId 
   * @returns {boolean}
   */
  deleteGame(channelId) {
    return this.games.delete(channelId);
  }
}

// Global instance
export const gameManager = new GameManager();
