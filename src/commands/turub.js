import { SlashCommandBuilder, PermissionsBitField } from 'discord.js';
import { gameManager } from '../game/GameManager.js';
import { GameState } from '../game/TurubGame.js';
import {
  createLobbyEmbed,
  createTurnEmbed,
  createHandEmbed,
  createScoreboardEmbed
} from '../ui/embeds.js';
import {
  createLobbyComponents,
  createTurnComponents,
  createTakeCardSelect,
  createPutCardSelect
} from '../ui/components.js';
import { gameStorage } from '../db/storage.js';

/**
 * Slash Command definition for /turub
 */
export const turubSlashCommand = new SlashCommandBuilder()
  .setName('turub')
  .setDescription('Somali Turub card game commands')
  .addSubcommand(sub =>
    sub.setName('create').setDescription('Create a new Somali Turub game in this channel')
  )
  .addSubcommand(sub =>
    sub.setName('join').setDescription('Join the game lobby in this channel')
  )
  .addSubcommand(sub =>
    sub.setName('start').setDescription('Start the game when 2-4 players have joined')
  )
  .addSubcommand(sub =>
    sub.setName('hand').setDescription('Show your cards privately')
  )
  .addSubcommand(sub =>
    sub.setName('badda').setDescription('Show the current Badda cards')
  )
  .addSubcommand(sub =>
    sub.setName('score').setDescription('Show the current scoreboard')
  )
  .addSubcommand(sub =>
    sub.setName('end').setDescription('End the active game (Host or Admin only)')
  );

/**
 * Main command router for $turub prefix commands and /turub slash commands.
 */
export async function handleTurubCommand(interactionOrMessage, subcommand, args = []) {
  const isInteraction = Boolean(interactionOrMessage.isChatInputCommand);
  const channelId = interactionOrMessage.channelId;
  const user = isInteraction ? interactionOrMessage.user : interactionOrMessage.author;
  const sub = (subcommand || '').toLowerCase().trim();

  // Helper response function
  const reply = async (options) => {
    if (isInteraction) {
      if (interactionOrMessage.replied || interactionOrMessage.deferred) {
        return await interactionOrMessage.followUp(options);
      }
      return await interactionOrMessage.reply(options);
    } else {
      return await interactionOrMessage.channel.send(options);
    }
  };

  switch (sub) {
    case 'create': {
      const res = gameManager.createGame(channelId, user.id, user.username);
      if (!res.success) {
        return reply({ content: `❌ ${res.message}`, ephemeral: true });
      }
      const embed = createLobbyEmbed(res.game);
      const components = [createLobbyComponents(res.game)];
      return reply({ embeds: [embed], components });
    }

    case 'join': {
      const game = gameManager.getGame(channelId);
      if (!game) {
        return reply({ content: '❌ No Turub game exists in this channel. Use `$turub create` first.', ephemeral: true });
      }
      const res = game.addPlayer(user.id, user.username);
      if (!res.success) {
        return reply({ content: `❌ ${res.message}`, ephemeral: true });
      }
      const embed = createLobbyEmbed(game);
      const components = [createLobbyComponents(game)];
      return reply({ content: `✅ ${res.message}`, embeds: [embed], components });
    }

    case 'start': {
      const game = gameManager.getGame(channelId);
      if (!game) {
        return reply({ content: '❌ No Turub game exists in this channel. Use `$turub create` first.', ephemeral: true });
      }

      // Check player count rule: Minimum 2 players, Maximum 4 players. 1 player cannot start.
      if (game.players.length < 2) {
        return reply({ content: 'At least 2 players are required to start the game.' });
      }

      const res = game.startGame(user.id);
      if (!res.success) {
        return reply({ content: `❌ ${res.message}` });
      }

      const embed = createTurnEmbed(game);
      const components = [createTurnComponents(game)];
      return reply({ content: `🚀 **Game Started!**\n${res.message}`, embeds: [embed], components });
    }

    case 'hand': {
      const game = gameManager.getGame(channelId);
      if (!game || game.state !== GameState.IN_PROGRESS) {
        return reply({ content: '❌ There is no active game in progress in this channel.', ephemeral: true });
      }
      const player = game.players.find(p => p.id === user.id);
      if (!player) {
        return reply({ content: '❌ You are not a player in this game.', ephemeral: true });
      }
      const embed = createHandEmbed(player);
      return reply({ embeds: [embed], ephemeral: true });
    }

    case 'badda': {
      const game = gameManager.getGame(channelId);
      if (!game || game.state !== GameState.IN_PROGRESS) {
        return reply({ content: '❌ There is no active game in progress in this channel.', ephemeral: true });
      }
      const baddaText = game.badda.length > 0
        ? game.badda.map(c => `\`[ ${c.toString()} ]\``).join('  ')
        : '*Badda is empty!*';

      return reply({ content: `🃏 **Current Badda Cards:**\n${baddaText}` });
    }

    case 'score': {
      const game = gameManager.getGame(channelId);
      if (!game) {
        return reply({ content: '❌ No Turub game found in this channel.', ephemeral: true });
      }
      const isFinal = game.state === GameState.ENDED;
      const embed = createScoreboardEmbed(game, isFinal);
      return reply({ embeds: [embed] });
    }

    case 'end': {
      const game = gameManager.getGame(channelId);
      if (!game) {
        return reply({ content: '❌ No Turub game exists in this channel.', ephemeral: true });
      }
      const member = interactionOrMessage.member;
      const isAdmin = member && member.permissions ? member.permissions.has(PermissionsBitField.Flags.Administrator) : false;

      const res = game.forceEndGame(user.id, isAdmin);
      if (!res.success) {
        return reply({ content: `❌ ${res.message}`, ephemeral: true });
      }

      gameStorage.recordGame(game);
      const finalEmbed = createScoreboardEmbed(game, true);
      gameManager.deleteGame(channelId);

      return reply({ content: '🛑 **Game Ended.** Here are the final scores:', embeds: [finalEmbed] });
    }

    default: {
      return reply({
        content: (
          `🎴 **Somali Turub Commands:**\n` +
          `• \`$turub create\` — Create a new game\n` +
          `• \`$turub join\` — Join the game\n` +
          `• \`$turub start\` — Start the game (2–4 players)\n` +
          `• \`$turub hand\` — Show your private cards\n` +
          `• \`$turub badda\` — Show current Badda cards\n` +
          `• \`$turub score\` — Show live scoreboard\n` +
          `• \`$turub end\` — End the game`
        )
      });
    }
  }
}

/**
 * Handles button & select menu interactions.
 * @param {import('discord.js').Interaction} interaction 
 */
export async function handleTurubInteraction(interaction) {
  if (!interaction.isButton() && !interaction.isStringSelectMenu()) return;

  const { customId, channelId, user } = interaction;
  if (!customId.startsWith('btn_') && !customId.startsWith('select_')) return;

  const game = gameManager.getGame(channelId);
  if (!game) {
    return interaction.reply({ content: '❌ No active Turub game found in this channel.', ephemeral: true });
  }

  // Lobby Buttons
  if (customId === 'btn_join') {
    const res = game.addPlayer(user.id, user.username);
    if (!res.success) {
      return interaction.reply({ content: `❌ ${res.message}`, ephemeral: true });
    }
    const embed = createLobbyEmbed(game);
    const components = [createLobbyComponents(game)];
    return interaction.update({ embeds: [embed], components });
  }

  if (customId === 'btn_leave') {
    const res = game.removePlayer(user.id);
    if (!res.success) {
      return interaction.reply({ content: `❌ ${res.message}`, ephemeral: true });
    }
    if (game.state === GameState.ENDED) {
      gameManager.deleteGame(channelId);
      return interaction.update({ content: '🛑 Lobby closed.', embeds: [], components: [] });
    }
    const embed = createLobbyEmbed(game);
    const components = [createLobbyComponents(game)];
    return interaction.update({ embeds: [embed], components });
  }

  if (customId === 'btn_start') {
    if (game.players.length < 2) {
      return interaction.reply({ content: 'At least 2 players are required to start the game.', ephemeral: true });
    }
    const res = game.startGame(user.id);
    if (!res.success) {
      return interaction.reply({ content: `❌ ${res.message}`, ephemeral: true });
    }
    const embed = createTurnEmbed(game);
    const components = [createTurnComponents(game)];
    return interaction.update({ content: `🚀 **Game Started!**\n${res.message}`, embeds: [embed], components });
  }

  // Turn Buttons
  const current = game.getCurrentPlayer();
  const player = game.players.find(p => p.id === user.id);

  if (customId === 'btn_view_hand') {
    if (!player) {
      return interaction.reply({ content: '❌ You are not a player in this game.', ephemeral: true });
    }
    const embed = createHandEmbed(player);
    return interaction.reply({ embeds: [embed], ephemeral: true });
  }

  if (customId === 'btn_view_score') {
    const embed = createScoreboardEmbed(game, game.state === GameState.ENDED);
    return interaction.reply({ embeds: [embed], ephemeral: true });
  }

  // Validate active turn for action buttons
  if (['btn_take_card', 'btn_put_card', 'btn_use_joker'].includes(customId)) {
    if (!current || current.id !== user.id) {
      return interaction.reply({ content: `❌ It's not your turn! Waiting for <@${current.id}>.`, ephemeral: true });
    }
  }

  if (customId === 'btn_take_card') {
    const selectRow = createTakeCardSelect(game, current);
    if (!selectRow) {
      return interaction.reply({
        content: '❌ You have no cards in your hand that match any rank in the Badda! Choose **Put Card** instead.',
        ephemeral: true
      });
    }
    return interaction.reply({
      content: '🎯 **Select a matching pair to play & capture:**',
      components: [selectRow],
      ephemeral: true
    });
  }

  if (customId === 'btn_put_card') {
    const selectRow = createPutCardSelect(current);
    return interaction.reply({
      content: '📥 **Select a card to place into Badda:**',
      components: [selectRow],
      ephemeral: true
    });
  }

  if (customId === 'btn_use_joker') {
    const res = game.useJoker(user.id);
    if (!res.success) {
      return interaction.reply({ content: `❌ ${res.message}`, ephemeral: true });
    }

    await interaction.reply({ content: `✅ ${res.message}`, ephemeral: false });
    return updateGameStateView(interaction, game);
  }

  // Select Menu Actions
  if (customId === 'select_take_card') {
    const value = interaction.values[0]; // e.g. "take:3_♠:3_♥"
    const [, handCardId, baddaCardId] = value.split(':');

    const res = game.takeCard(user.id, handCardId, baddaCardId);
    if (!res.success) {
      return interaction.reply({ content: `❌ ${res.message}`, ephemeral: true });
    }

    await interaction.reply({ content: `✅ ${res.message}`, ephemeral: false });
    return updateGameStateView(interaction, game);
  }

  if (customId === 'select_put_card') {
    const value = interaction.values[0]; // e.g. "put:K_♦"
    const [, handCardId] = value.split(':');

    const res = game.putCard(user.id, handCardId);
    if (!res.success) {
      return interaction.reply({ content: `❌ ${res.message}`, ephemeral: true });
    }

    await interaction.reply({ content: `✅ ${res.message}`, ephemeral: false });
    return updateGameStateView(interaction, game);
  }
}

/**
 * Updates channel view or ends game if completed.
 */
async function updateGameStateView(interaction, game) {
  if (game.state === GameState.ENDED) {
    gameStorage.recordGame(game);
    const finalEmbed = createScoreboardEmbed(game, true);
    gameManager.deleteGame(game.channelId);
    return interaction.channel.send({ content: '🎉 **GAME OVER!** Final Results:', embeds: [finalEmbed] });
  }

  const embed = createTurnEmbed(game);
  const components = [createTurnComponents(game)];
  return interaction.channel.send({ embeds: [embed], components });
}
