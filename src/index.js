import { Client, GatewayIntentBits, REST, Routes } from 'discord.js';
import dotenv from 'dotenv';
import { handleTurubCommand, handleTurubInteraction, turubSlashCommand } from './commands/turub.js';

dotenv.config();

const token = (process.env.DISCORD_TOKEN || '').trim();
const clientId = (process.env.DISCORD_CLIENT_ID || '').trim();
const prefix = process.env.BOT_PREFIX || '$';

if (!token) {
  console.error('❌ DISCORD_TOKEN is missing in environment variables. Please check your .env file.');
  process.exit(1);
}

// Initialize Client with required Gateway Intents
const client = new Client({
  intents: [
    GatewayIntentBits.Guilds,
    GatewayIntentBits.GuildMessages,
    GatewayIntentBits.MessageContent
  ]
});

// Event: Bot Ready
client.once('ready', async () => {
  console.log(`✅ Somali Turub Bot logged in as ${client.user.tag} (ID: ${client.user.id})`);
  console.log(`Bot Prefix configured as: "${prefix}"`);

  // Register Slash Commands globally or per guild if CLIENT_ID provided
  if (clientId) {
    try {
      const rest = new REST({ version: '10' }).setToken(token);
      console.log('Registering /turub slash command...');
      await rest.put(
        Routes.applicationCommands(clientId),
        { body: [turubSlashCommand.toJSON()] }
      );
      console.log('✅ Registered /turub slash command successfully.');
    } catch (err) {
      console.warn('⚠️ Could not register slash command automatically:', err.message);
    }
  }
});

// Event: Message Creation (Handles $ prefix commands e.g. "$turub create")
client.on('messageCreate', async (message) => {
  if (message.author.bot || !message.content) return;

  const content = message.content.trim();

  // Check prefix $ or $turub
  if (content.startsWith(`${prefix}turub`) || content.startsWith('$turub')) {
    const parts = content.split(/\s+/);
    // parts[0] is "$turub" or `${prefix}turub`
    const subcommand = parts[1] || '';
    const args = parts.slice(2);

    try {
      await handleTurubCommand(message, subcommand, args);
    } catch (error) {
      console.error('Error executing prefix command:', error);
      await message.channel.send('❌ An error occurred while processing your command.');
    }
  }
});

// Event: Interaction Creation (Handles slash commands, buttons, and select menus)
client.on('interactionCreate', async (interaction) => {
  try {
    if (interaction.isChatInputCommand()) {
      if (interaction.commandName === 'turub') {
        const subcommand = interaction.options.getSubcommand();
        await handleTurubCommand(interaction, subcommand);
      }
    } else if (interaction.isButton() || interaction.isStringSelectMenu()) {
      await handleTurubInteraction(interaction);
    }
  } catch (error) {
    console.error('Error handling interaction:', error);
    if (interaction.isRepliable() && !interaction.replied) {
      await interaction.reply({ content: '❌ An error occurred processing this interaction.', ephemeral: true });
    }
  }
});

client.login(token);
