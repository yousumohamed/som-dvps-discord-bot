import fs from 'fs';
import path from 'path';

/**
 * Storage adapter for Somali Turub game statistics and history.
 * Default: File-based JSON storage (easily replaceable with SQLite / PostgreSQL).
 */
export class GameStorage {
  constructor() {
    this.dataPath = path.resolve(process.cwd(), 'data_turub.json');
    this.history = [];
    this.playerStats = {};
    this.loadData();
  }

  /**
   * Load existing data from file.
   */
  loadData() {
    try {
      if (fs.existsSync(this.dataPath)) {
        const raw = fs.readFileSync(this.dataPath, 'utf-8');
        const parsed = JSON.parse(raw);
        this.history = parsed.history || [];
        this.playerStats = parsed.playerStats || {};
      }
    } catch (e) {
      console.warn('Failed to load storage file, starting fresh:', e.message);
    }
  }

  /**
   * Save data to file.
   */
  saveData() {
    try {
      const data = {
        history: this.history,
        playerStats: this.playerStats
      };
      fs.writeFileSync(this.dataPath, JSON.stringify(data, null, 2));
    } catch (e) {
      console.error('Failed to save game storage:', e.message);
    }
  }

  /**
   * Record a completed game and update player statistics.
   * @param {import('../game/TurubGame.js').TurubGame} game 
   */
  recordGame(game) {
    const scores = game.getScores();
    scores.sort((a, b) => b.totalScore - a.totalScore);

    const winner = scores.length > 0 ? scores[0] : null;

    const gameRecord = {
      gameId: `${game.channelId}_${Date.now()}`,
      channelId: game.channelId,
      timestamp: new Date().toISOString(),
      roundCount: game.roundNumber,
      playersCount: game.players.length,
      scores: scores.map(s => ({
        userId: s.player.id,
        username: s.username,
        score: s.totalScore,
        capturedCount: s.capturedCount,
        jokersUsed: s.jokersUsed
      })),
      winnerId: winner ? winner.player.id : null
    };

    this.history.push(gameRecord);

    // Update cumulative player stats
    for (const s of scores) {
      const id = s.player.id;
      if (!this.playerStats[id]) {
        this.playerStats[id] = {
          userId: id,
          username: s.username,
          gamesPlayed: 0,
          wins: 0,
          totalScore: 0,
          totalCaptured: 0,
          jokersUsed: 0
        };
      }

      const stats = this.playerStats[id];
      stats.username = s.username; // update name
      stats.gamesPlayed += 1;
      if (winner && winner.player.id === id) {
        stats.wins += 1;
      }
      stats.totalScore += s.totalScore;
      stats.totalCaptured += s.capturedCount;
      stats.jokersUsed += s.jokersUsed;
    }

    this.saveData();
  }

  /**
   * Get stats for a user.
   * @param {string} userId 
   */
  getUserStats(userId) {
    return this.playerStats[userId] || null;
  }
}

export const gameStorage = new GameStorage();
