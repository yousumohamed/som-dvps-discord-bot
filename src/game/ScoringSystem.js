/**
 * Configurable scoring system for Somali Turub.
 */
export class ScoringSystem {
  /**
   * @param {Object} config - Optional custom scoring rules
   */
  constructor(config = {}) {
    this.config = {
      pointsPerCapturedCard: config.pointsPerCapturedCard ?? 1,
      pointsPerJokerUsed: config.pointsPerJokerUsed ?? 0,
      majorityCapturedBonus: config.majorityCapturedBonus ?? 3,
      specialCardPoints: config.specialCardPoints ?? {},
      ...config
    };
  }

  /**
   * Update configuration at runtime.
   * @param {Object} newConfig 
   */
  updateConfig(newConfig) {
    this.config = { ...this.config, ...newConfig };
  }

  /**
   * Calculate scores for all players in a game.
   * @param {Player[]} players 
   * @returns {Array<{player: Player, capturedCount: number, jokersUsed: number, basePoints: number, bonusPoints: number, totalScore: number}>}
   */
  calculateScores(players) {
    if (!players || players.length === 0) return [];

    // Find majority captured card count
    let maxCaptured = -1;
    for (const p of players) {
      if (p.getCapturedCount() > maxCaptured) {
        maxCaptured = p.getCapturedCount();
      }
    }

    // Determine if single player has majority
    const majorityPlayers = players.filter(p => p.getCapturedCount() === maxCaptured && maxCaptured > 0);
    const hasSingleMajority = majorityPlayers.length === 1;

    return players.map(player => {
      const capturedCount = player.getCapturedCount();
      const jokersUsed = player.jokersUsed;

      // Base points from captured count
      let basePoints = capturedCount * this.config.pointsPerCapturedCard;

      // Special card extra points
      for (const card of player.capturedCards) {
        if (this.config.specialCardPoints[card.id]) {
          basePoints += this.config.specialCardPoints[card.id];
        }
      }

      // Bonus points (Jokers used + Majority bonus)
      let bonusPoints = jokersUsed * this.config.pointsPerJokerUsed;
      if (hasSingleMajority && player.getCapturedCount() === maxCaptured) {
        bonusPoints += this.config.majorityCapturedBonus;
      }

      const totalScore = basePoints + bonusPoints;

      return {
        player,
        username: player.username,
        capturedCount,
        jokersUsed,
        basePoints,
        bonusPoints,
        totalScore
      };
    });
  }
}
