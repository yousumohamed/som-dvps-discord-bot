import { Deck } from '../src/game/Deck.js';
import { TurubGame, GameState } from '../src/game/TurubGame.js';
import { GameManager } from '../src/game/GameManager.js';
import { ScoringSystem } from '../src/game/ScoringSystem.js';
import { Card } from '../src/game/Card.js';

function runTests() {
  console.log('=== Running Somali Turub Game Engine Tests ===\n');

  // Test 1: Deck Initialization (54 cards: 52 standard + 2 Jokers)
  console.log('Test 1: Deck initialization...');
  const deck = new Deck();
  if (deck.cardsRemaining() !== 54) {
    throw new Error(`Expected 54 cards, found ${deck.cardsRemaining()}`);
  }
  const jokers = deck.cards.filter(c => c.isJoker);
  if (jokers.length !== 2) {
    throw new Error(`Expected 2 Jokers, found ${jokers.length}`);
  }
  console.log('  ✅ Deck contains exactly 54 cards (52 normal + 2 Jokers).\n');

  // Test 2: Player count rules
  console.log('Test 2: Player count rules & 1-player start prevention...');
  const game = new TurubGame('channel_1', 'user_1', 'HostPlayer');
  
  // Try starting with 1 player
  const startResult1 = game.startGame('user_1');
  if (startResult1.success) {
    throw new Error('Game should NOT start with only 1 player.');
  }
  if (startResult1.message !== 'At least 2 players are required to start the game.') {
    throw new Error(`Unexpected message: ${startResult1.message}`);
  }
  console.log('  ✅ 1 player start blocked with message: "At least 2 players are required to start the game."');

  // Add 2nd player
  game.addPlayer('user_2', 'PlayerTwo');
  const startResult2 = game.startGame('user_1');
  if (!startResult2.success) {
    throw new Error(`Failed to start 2-player game: ${startResult2.message}`);
  }
  console.log('  ✅ 2-player game started successfully.');
  if (game.players[0].hand.length !== 4 || game.players[1].hand.length !== 4) {
    throw new Error('Each player should have 4 cards.');
  }
  if (game.badda.length !== 4) {
    throw new Error('Badda should have 4 cards.');
  }
  // 54 - (4*2 + 4) = 54 - 12 = 42
  if (game.deck.cardsRemaining() !== 42) {
    throw new Error(`Expected 42 remaining cards, got ${game.deck.cardsRemaining()}`);
  }
  console.log('  ✅ Initial deal: 4 cards to each player, 4 to Badda, 42 remaining in deck.\n');

  // Test 3: Take Card action (Matching rank capture)
  console.log('Test 3: Take Card (Rank match capture)...');
  const game3 = new TurubGame('channel_3', 'p1', 'Player 1');
  game3.addPlayer('p2', 'Player 2');
  game3.startGame('p1');

  // Manually insert known match for deterministic test
  const testP1 = game3.players[0];
  testP1.hand[0] = new Card('7', '♠');
  game3.badda[0] = new Card('7', '♥');

  const p1CardCountBefore = testP1.getCapturedCount();
  const takeRes = game3.takeCard('p1', testP1.hand[0].id, game3.badda[0].id);
  if (!takeRes.success) {
    throw new Error(`takeCard failed: ${takeRes.message}`);
  }
  if (testP1.getCapturedCount() !== p1CardCountBefore + 2) {
    throw new Error('Captured card count should increase by 2 (played + matched).');
  }
  console.log('  ✅ Played matching rank 7 and captured 2 cards into pool.\n');

  // Test 4: Put Card action
  console.log('Test 4: Put Card in Badda...');
  const currentP2 = game3.getCurrentPlayer(); // Should now be p2
  const p2HandCard = currentP2.hand[0];
  const baddaCountBefore = game3.badda.length;

  const putRes = game3.putCard(currentP2.id, p2HandCard.id);
  if (!putRes.success) {
    throw new Error(`putCard failed: ${putRes.message}`);
  }
  if (game3.badda.length !== baddaCountBefore + 1) {
    throw new Error('Badda length should increase by 1 after putCard.');
  }
  console.log('  ✅ Card successfully placed into Badda.\n');

  // Test 5: Joker Sweep action
  console.log('Test 5: Joker Sweep action...');
  const game5 = new TurubGame('channel_5', 'j1', 'JokerPlayer1');
  game5.addPlayer('j2', 'Player 2');
  game5.startGame('j1');

  const j1 = game5.players[0];
  j1.hand[0] = new Card('Joker 1', '🃏', true, 'Joker_1');
  game5.badda = [
    new Card('3', '♠'),
    new Card('7', '♥'),
    new Card('K', '♦'),
    new Card('9', '♣')
  ]; // 4 cards in Badda

  const jokerRes = game5.useJoker('j1');
  if (!jokerRes.success) {
    throw new Error(`useJoker failed: ${jokerRes.message}`);
  }
  if (game5.badda.length !== 0) {
    throw new Error('Badda should be empty after Joker sweep.');
  }
  // 4 Badda cards + 1 Joker card = 5 cards captured
  if (j1.getCapturedCount() !== 5) {
    throw new Error(`Expected 5 captured cards, got ${j1.getCapturedCount()}`);
  }
  if (j1.jokersUsed !== 1) {
    throw new Error('Jokers used count should be 1.');
  }
  console.log('  ✅ Joker sweep captured ALL 4 Badda cards + Joker (total 5 cards).\n');

  // Test 6: Multi-channel game manager
  console.log('Test 6: Multi-channel Game Manager isolation...');
  const manager = new GameManager();
  manager.createGame('chan_A', 'userA', 'Alice');
  manager.createGame('chan_B', 'userB', 'Bob');

  if (!manager.hasGame('chan_A') || !manager.hasGame('chan_B')) {
    throw new Error('GameManager failed to store independent games.');
  }
  const gameA = manager.getGame('chan_A');
  const gameB = manager.getGame('chan_B');
  if (gameA.hostId === gameB.hostId) {
    throw new Error('Games are not isolated.');
  }
  console.log('  ✅ Independent games running concurrently in chan_A and chan_B.\n');

  // Test 7: Scoring System
  console.log('Test 7: Configurable Scoring System...');
  const scoring = new ScoringSystem({ pointsPerCapturedCard: 1, majorityCapturedBonus: 3 });
  const p1Obj = game5.players[0]; // captured 5 cards
  const p2Obj = game5.players[1]; // captured 0 cards
  const scores = scoring.calculateScores([p1Obj, p2Obj]);

  const p1Score = scores.find(s => s.player.id === 'j1');
  // 5 captured (5 pts) + majority bonus (3 pts) = 8 pts
  if (p1Score.totalScore !== 8) {
    throw new Error(`Expected total score 8, got ${p1Score.totalScore}`);
  }
  console.log('  ✅ Scoring calculated accurately: 5 base pts + 3 majority bonus = 8 pts.\n');

  console.log('🎉 ALL TESTS PASSED SUCCESSFULLY!');
}

runTests();
