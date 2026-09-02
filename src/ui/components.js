import {
  ActionRowBuilder,
  ButtonBuilder,
  ButtonStyle,
  StringSelectMenuBuilder,
  StringSelectMenuOptionBuilder
} from 'discord.js';

/**
 * Action row for the game lobby.
 * @param {import('../game/TurubGame.js').TurubGame} game 
 * @returns {ActionRowBuilder<ButtonBuilder>}
 */
export function createLobbyComponents(game) {
  return new ActionRowBuilder().addComponents(
    new ButtonBuilder()
      .setCustomId('btn_join')
      .setLabel('Join Game')
      .setStyle(ButtonStyle.Success)
      .setEmoji('🎮')
      .setDisabled(game.players.length >= 4),

    new ButtonBuilder()
      .setCustomId('btn_start')
      .setLabel('Start Game')
      .setStyle(ButtonStyle.Primary)
      .setEmoji('🚀'),

    new ButtonBuilder()
      .setCustomId('btn_leave')
      .setLabel('Leave Lobby')
      .setStyle(ButtonStyle.Danger)
  );
}

/**
 * Action row for turn buttons during game.
 * @param {import('../game/TurubGame.js').TurubGame} game 
 * @returns {ActionRowBuilder<ButtonBuilder>}
 */
export function createTurnComponents(game) {
  const current = game.getCurrentPlayer();
  const hasJoker = current ? current.hasJoker() : false;

  return new ActionRowBuilder().addComponents(
    new ButtonBuilder()
      .setCustomId('btn_take_card')
      .setLabel('Take Card')
      .setStyle(ButtonStyle.Primary)
      .setEmoji('🎯'),

    new ButtonBuilder()
      .setCustomId('btn_put_card')
      .setLabel('Put Card')
      .setStyle(ButtonStyle.Secondary)
      .setEmoji('📥'),

    new ButtonBuilder()
      .setCustomId('btn_use_joker')
      .setLabel('Use Joker')
      .setStyle(ButtonStyle.Success)
      .setEmoji('🃏')
      .setDisabled(!hasJoker),

    new ButtonBuilder()
      .setCustomId('btn_view_hand')
      .setLabel('View Hand')
      .setStyle(ButtonStyle.Secondary)
      .setEmoji('👁️'),

    new ButtonBuilder()
      .setCustomId('btn_view_score')
      .setLabel('Scoreboard')
      .setStyle(ButtonStyle.Secondary)
      .setEmoji('📊')
  );
}

/**
 * Select menu for matching cards capture (Take Card).
 * @param {import('../game/TurubGame.js').TurubGame} game 
 * @param {import('../game/Player.js').Player} player 
 * @returns {ActionRowBuilder<StringSelectMenuBuilder>|null}
 */
export function createTakeCardSelect(game, player) {
  const validMatches = game.getValidMatches(player);
  if (validMatches.length === 0) return null;

  const select = new StringSelectMenuBuilder()
    .setCustomId('select_take_card')
    .setPlaceholder('Select a matching pair to capture...');

  const options = validMatches.map((m, index) => {
    return new StringSelectMenuOptionBuilder()
      .setLabel(`Play ${m.handCard.toString()} -> Capture ${m.baddaCard.toString()} from Badda`)
      .setDescription(`Play ${m.handCard.getLabel()} matching ${m.baddaCard.getLabel()}`)
      .setValue(`take:${m.handCard.id}:${m.baddaCard.id}`)
      .setEmoji('🎯');
  });

  select.addOptions(options.slice(0, 25)); // Max 25 select menu options
  return new ActionRowBuilder().addComponents(select);
}

/**
 * Select menu for putting a card into Badda.
 * @param {import('../game/Player.js').Player} player 
 * @returns {ActionRowBuilder<StringSelectMenuBuilder>}
 */
export function createPutCardSelect(player) {
  const select = new StringSelectMenuBuilder()
    .setCustomId('select_put_card')
    .setPlaceholder('Select a card from your hand to place in Badda...');

  const options = player.hand.map(card => {
    return new StringSelectMenuOptionBuilder()
      .setLabel(`Place ${card.toString()} into Badda`)
      .setDescription(card.getLabel())
      .setValue(`put:${card.id}`)
      .setEmoji('📥');
  });

  select.addOptions(options);
  return new ActionRowBuilder().addComponents(select);
}
