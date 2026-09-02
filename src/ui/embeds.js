import { EmbedBuilder } from 'discord.js';
import { GameState } from '../game/TurubGame.js';

const PRIMARY_COLOR = 0x00A86B; // Vibrant jade/emerald
const ACCENT_COLOR = 0xFFD700;  // Gold
const ENDED_COLOR = 0xE74C3C;   // Red

/**
 * Creates lobby embed when waiting for players.
 * @param {import('../game/TurubGame.js').TurubGame} game 
 * @returns {EmbedBuilder}
 */
export function createLobbyEmbed(game) {
  const playerList = game.players.map((p, index) => {
    const isHost = p.id === game.hostId ? ' 👑 (Host)' : '';
    return `${index + 1}. **${p.username}**${isHost}`;
  }).join('\n');

  return new EmbedBuilder()
    .setTitle('🎴 Somali Turub — Game Lobby')
    .setColor(PRIMARY_COLOR)
    .setDescription(
      `Welcome to **Somali Turub**!\n\n` +
      `**Joined Players (${game.players.length}/4):**\n${playerList}\n\n` +
      `*Minimum 2 players required to start. Host can start when ready.*`
    )
    .setFooter({ text: 'Use $turub join or /turub join to enter!' });
}

/**
 * Creates main turn game embed.
 * @param {import('../game/TurubGame.js').TurubGame} game 
 * @returns {EmbedBuilder}
 */
export function createTurnEmbed(game) {
  const current = game.getCurrentPlayer();

  // Badda cards text
  const baddaText = game.badda.length > 0
    ? game.badda.map(c => `\`[ ${c.toString()} ]\``).join('  ')
    : '*Badda is currently empty!*';

  // Players summary
  const playerStats = game.players.map(p => {
    const isCurrent = p.id === current.id ? '▶️ ' : '👤 ';
    const jokerBadge = p.hasJoker() ? ' 🃏' : '';
    return `${isCurrent}**${p.username}**: ${p.hand.length} card(s) in hand | ${p.getCapturedCount()} captured${jokerBadge}`;
  }).join('\n');

  return new EmbedBuilder()
    .setTitle(`🎴 Somali Turub — Round ${game.roundNumber}`)
    .setColor(ACCENT_COLOR)
    .setDescription(`It's **<@${current.id}>**'s turn!`)
    .addFields(
      {
        name: '🃏 Badda (Center Cards)',
        value: baddaText,
        inline: false
      },
      {
        name: '👥 Players Status',
        value: playerStats,
        inline: false
      },
      {
        name: '📦 Remaining Deck',
        value: `**${game.deck.cardsRemaining()}** cards left in deck`,
        inline: true
      },
      {
        name: '🔄 Round',
        value: `Round **${game.roundNumber}**`,
        inline: true
      }
    )
    .setFooter({ text: 'Click buttons below to take action or view your hand privately.' });
}

/**
 * Creates private hand embed (ephemeral).
 * @param {import('../game/Player.js').Player} player 
 * @returns {EmbedBuilder}
 */
export function createHandEmbed(player) {
  const cardsText = player.hand.length > 0
    ? player.hand.map((c, i) => `**${i + 1}.** \`[ ${c.toString()} ]\` — ${c.getLabel()}`).join('\n')
    : '*You have no cards remaining in your hand.*';

  return new EmbedBuilder()
    .setTitle(`🎴 Your Hand (${player.username})`)
    .setColor(PRIMARY_COLOR)
    .setDescription(cardsText)
    .addFields(
      { name: 'Captured Cards Count', value: `${player.getCapturedCount()} cards`, inline: true },
      { name: 'Jokers Held', value: player.hasJoker() ? 'Yes 🃏' : 'None', inline: true }
    )
    .setFooter({ text: 'Only you can see this message.' });
}

/**
 * Creates scoreboard embed.
 * @param {import('../game/TurubGame.js').TurubGame} game 
 * @param {boolean} isFinal 
 * @returns {EmbedBuilder}
 */
export function createScoreboardEmbed(game, isFinal = false) {
  const scores = game.getScores();

  // Sort by total score descending
  scores.sort((a, b) => b.totalScore - a.totalScore);

  const title = isFinal ? '🏆 Somali Turub — Final Game Results' : '📊 Somali Turub — Scoreboard';
  const color = isFinal ? ACCENT_COLOR : PRIMARY_COLOR;

  const embed = new EmbedBuilder()
    .setTitle(title)
    .setColor(color);

  if (isFinal && scores.length > 0) {
    const winner = scores[0];
    embed.setDescription(`🎉 **WINNER:** **${winner.username}** with **${winner.totalScore}** points!`);
  }

  for (let i = 0; i < scores.length; i++) {
    const s = scores[i];
    const rankEmoji = i === 0 ? '🥇' : i === 1 ? '🥈' : i === 2 ? '🥉' : '🎖️';
    embed.addFields({
      name: `${rankEmoji} ${s.username}`,
      value: (
        `• **Total Score:** ${s.totalScore} pts\n` +
        `• **Captured Cards:** ${s.capturedCount} (${s.basePoints} pts)\n` +
        `• **Jokers Used:** ${s.jokersUsed}\n` +
        `• **Bonus Points:** ${s.bonusPoints} pts`
      ),
      inline: true
    });
  }

  embed.setFooter({ text: 'Somali Turub Card Game' });
  return embed;
}
