# Somali Turub — Complete Discord Bot Game Guide (Node.js)

**Somali Turub** is a traditional card game built for Discord using **Node.js** and **`discord.js` v14**.

---

## 📋 Features

- 🎴 **54-Card Deck**: 52 standard playing cards + 2 Jokers.
- 👥 **2 to 4 Players**: Supports 2, 3, or 4 players per game. Enforces minimum 2-player rule to start.
- 🃏 **Joker Wildcard Sweep**: Playing a Joker sweeps and captures ALL cards currently in the Badda!
- 🎯 **Match Captures & Badda Placement**: Take matching rank cards from Badda or place cards in Badda when unable/unwilling to match.
- 🔄 **Multi-Round Deals**: Automatically deals 4 new cards to each player every round until the deck is exhausted.
- 🌐 **Multi-Channel Support**: Unlimited simultaneous isolated game sessions across different Discord channels.
- 💬 **Prefix & Slash Commands**: Fully supports `$turub` prefix commands (`$turub create`, `$turub join`, etc.) as well as `/turub` slash commands.
- 🎨 **Modern Interactive Discord UI**: Built with Discord Embeds, Buttons, Select Menus, and ephemeral hidden hand views.
- 📊 **Configurable Scoring System**: Calculates base points, joker usages, majority capture bonuses, and exports cumulative player statistics.

---

## 🛠️ Installation & Setup Instructions

### Prerequisites
- **Node.js**: v18.0.0 or higher
- **npm**: v9.0.0 or higher
- A **Discord Bot Token** from the [Discord Developer Portal](https://discord.com/developers/applications)

### 1. Clone & Install Dependencies

```bash
git clone <your-repository-url>
cd Python-discord-bot # or your project folder

# Install npm dependencies
npm install
```

### 2. Configure Environment Variables

Create a `.env` file in the root directory (or copy from `.env.example`):

```env
# Discord Bot Credentials
DISCORD_TOKEN=your_discord_bot_token_here
DISCORD_CLIENT_ID=your_discord_client_id_here

# Bot Prefix (Default: $)
BOT_PREFIX=$
```

> **Note:** Ensure your bot has the **Message Content Intent** enabled under Bot -> Privileged Gateway Intents in the Discord Developer Portal!

### 3. Run Automated Tests

Before launching, run the test suite to verify the game engine:

```bash
npm test
```

### 4. Start the Bot

```bash
npm start
```

---

## 🎮 Discord Commands (`$turub`)

All commands can be invoked using the `$` prefix or as Slash Commands (`/turub`):

| Prefix Command | Slash Command | Description |
| :--- | :--- | :--- |
| `$turub create` | `/turub create` | Create a new game lobby in the channel |
| `$turub join` | `/turub join` | Join an open game lobby (max 4 players) |
| `$turub start` | `/turub start` | Start the game (Host only; requires 2-4 players) |
| `$turub hand` | `/turub hand` | View your private cards (ephemeral response) |
| `$turub badda` | `/turub badda` | Display the current face-up Badda cards |
| `$turub score` | `/turub score` | View live game scoreboard |
| `$turub end` | `/turub end` | Force end the active game (Host or Admin only) |

---

## 🕹️ How to Play Somali Turub

1. **Lobby & Deal**:
   - Host runs `$turub create`.
   - Players join via `$turub join` or clicking the **Join Game** button.
   - Host starts via `$turub start`.
   - Each player gets **4 cards**, and **4 cards** are placed face-up in the center (**Badda**).

2. **Turn Actions**:
   - On your turn, choose ONE action using the interactive buttons:
     - 🎯 **Take Card**: Play a card from your hand that matches the rank of a card in Badda (e.g. 7 matches 7). Captures both cards into your pool.
     - 📥 **Put Card**: Place a card from your hand into the Badda if you cannot match or choose to hold cards.
     - 🃏 **Use Joker**: Enabled only if you hold a Joker card. Playing the Joker captures **ALL** cards currently in the Badda!
   - 👁️ **View Hand**: Click anytime to view your private cards.

3. **New Deals & Game End**:
   - When all players have used all 4 cards in hand, 4 more cards are dealt to everyone.
   - The game continues until the deck runs out of complete deals.
   - The player with the highest total score at the end wins!

---

## ⚙️ Customizing the Scoring System

The scoring logic is located in `src/game/ScoringSystem.js`. You can easily adjust point rules:

```javascript
// Example custom configuration:
const customScoring = new ScoringSystem({
  pointsPerCapturedCard: 1,      // 1 point per card captured
  pointsPerJokerUsed: 2,         // 2 bonus points per joker used
  majorityCapturedBonus: 5       // 5 bonus points for player with most captured cards
});
```

---

## 🗄️ Database Integration

Game logs and player stats are managed by `src/db/storage.js`.
By default, completed game records and player win/capture statistics are stored in `data_turub.json`.

To connect to **SQLite**, **PostgreSQL**, or **Prisma**, update the `recordGame()` method in `src/db/storage.js` to execute SQL insert/update statements.
