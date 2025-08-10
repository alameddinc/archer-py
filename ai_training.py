import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
import random
from collections import deque
import pickle
import os
from datetime import datetime
import matplotlib.pyplot as plt
from archer_arena import Game, Player, Arrow, Meteor, Obstacle
import pygame

# AI Configuration
OBSERVATION_SIZE = 24
ACTION_SIZE = 7
LEARNING_RATE = 0.001
GAMMA = 0.99  # Discount factor
EPSILON_START = 1.0
EPSILON_END = 0.01
EPSILON_DECAY = 0.995
BATCH_SIZE = 32
MEMORY_SIZE = 10000
TARGET_UPDATE = 100
SAVE_INTERVAL = 1000
RECORD_INTERVAL = 1000

class DQN(nn.Module):
    """Deep Q-Network for the AI agent"""
    def __init__(self, input_size, output_size):
        super(DQN, self).__init__()
        self.fc1 = nn.Linear(input_size, 128)
        self.fc2 = nn.Linear(128, 64)
        self.fc3 = nn.Linear(64, 32)
        self.fc4 = nn.Linear(32, output_size)
        
    def forward(self, x):
        x = torch.relu(self.fc1(x))
        x = torch.relu(self.fc2(x))
        x = torch.relu(self.fc3(x))
        x = self.fc4(x)
        return x

class ReplayBuffer:
    """Experience replay buffer for DQN training"""
    def __init__(self, capacity):
        self.buffer = deque(maxlen=capacity)
        
    def push(self, state, action, reward, next_state, done):
        self.buffer.append((state, action, reward, next_state, done))
        
    def sample(self, batch_size):
        batch = random.sample(self.buffer, batch_size)
        state, action, reward, next_state, done = zip(*batch)
        return (np.array(state), np.array(action), np.array(reward), 
                np.array(next_state), np.array(done))
        
    def __len__(self):
        return len(self.buffer)

class AIAgent:
    """AI Agent that learns to play the game"""
    def __init__(self, player_id=1, load_model=None):
        self.player_id = player_id
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
        # Neural networks
        self.q_network = DQN(OBSERVATION_SIZE, ACTION_SIZE).to(self.device)
        self.target_network = DQN(OBSERVATION_SIZE, ACTION_SIZE).to(self.device)
        self.target_network.load_state_dict(self.q_network.state_dict())
        
        # Training components
        self.optimizer = optim.Adam(self.q_network.parameters(), lr=LEARNING_RATE)
        self.memory = ReplayBuffer(MEMORY_SIZE)
        self.epsilon = EPSILON_START
        self.steps = 0
        
        # Statistics
        self.episode_rewards = []
        self.episode_wins = []
        self.losses = []
        
        # Load existing model if specified
        if load_model:
            self.load(load_model)
            
    def get_state(self, game_state):
        """Extract features from game state for the AI"""
        player = game_state['player']
        opponent = game_state['opponent']
        arrows = game_state['arrows']
        obstacles = game_state['obstacles']
        meteors = game_state['meteors']
        arena = game_state['arena']
        
        # Normalize positions relative to arena
        norm_x = (player.x - arena.left) / arena.width
        norm_y = (player.y - arena.top) / arena.height
        opp_norm_x = (opponent.x - arena.left) / arena.width
        opp_norm_y = (opponent.y - arena.top) / arena.height
        
        state = [
            # Player state (8 features)
            norm_x, norm_y,
            player.vx / 10, player.vy / 10,  # Normalized velocity
            player.health / 3,
            player.dash_cooldown / 90,
            player.shoot_cooldown / 25,
            np.cos(player.facing_angle), np.sin(player.facing_angle),
            
            # Opponent state (7 features)
            opp_norm_x, opp_norm_y,
            opponent.vx / 10, opponent.vy / 10,
            opponent.health / 3,
            opponent.dash_cooldown / 90,
            (opponent.x - player.x) / arena.width,  # Relative position
            (opponent.y - player.y) / arena.height,
            
            # Nearest arrows (6 features - up to 2 arrows)
            0, 0, 0, 0, 0, 0,  # Will be filled with arrow data
            
            # Nearest obstacle (2 features)
            0, 0,  # Will be filled with obstacle data
            
            # Meteor warning (1 feature)
            0  # Will be 1 if meteor is targeting player
        ]
        
        # Fill arrow information
        player_arrows = sorted(arrows, key=lambda a: 
                             np.sqrt((a.x - player.x)**2 + (a.y - player.y)**2))[:2]
        for i, arrow in enumerate(player_arrows):
            if i < 2:
                rel_x = (arrow.x - player.x) / arena.width
                rel_y = (arrow.y - player.y) / arena.height
                vel_x = arrow.vx / 20
                state[15 + i*3] = rel_x
                state[16 + i*3] = rel_y
                state[17 + i*3] = 1 if arrow.owner_color == opponent.color else -1
                
        # Fill obstacle information
        if obstacles:
            nearest_obs = min(obstacles, key=lambda o: 
                            np.sqrt((o.rect.centerx - player.x)**2 + 
                                   (o.rect.centery - player.y)**2))
            state[21] = (nearest_obs.rect.centerx - player.x) / arena.width
            state[22] = (nearest_obs.rect.centery - player.y) / arena.height
            
        # Check for meteor warning
        for meteor in meteors:
            if meteor.warning_time > 0:
                dist = np.sqrt((meteor.target_x - player.x)**2 + 
                             (meteor.target_y - player.y)**2)
                if dist < 100:
                    state[23] = 1
                    
        return np.array(state, dtype=np.float32)
        
    def select_action(self, state, training=True):
        """Select action using epsilon-greedy policy"""
        if training and random.random() < self.epsilon:
            return random.randint(0, ACTION_SIZE - 1)
        
        with torch.no_grad():
            state_tensor = torch.FloatTensor(state).unsqueeze(0).to(self.device)
            q_values = self.q_network(state_tensor)
            return q_values.argmax().item()
            
    def train_step(self):
        """Perform one training step"""
        if len(self.memory) < BATCH_SIZE:
            return
            
        # Sample batch from memory
        states, actions, rewards, next_states, dones = self.memory.sample(BATCH_SIZE)
        
        # Convert to tensors
        states = torch.FloatTensor(states).to(self.device)
        actions = torch.LongTensor(actions).to(self.device)
        rewards = torch.FloatTensor(rewards).to(self.device)
        next_states = torch.FloatTensor(next_states).to(self.device)
        dones = torch.FloatTensor(dones).to(self.device)
        
        # Current Q values
        current_q_values = self.q_network(states).gather(1, actions.unsqueeze(1))
        
        # Next Q values from target network
        next_q_values = self.target_network(next_states).max(1)[0].detach()
        target_q_values = rewards + (GAMMA * next_q_values * (1 - dones))
        
        # Compute loss
        loss = nn.MSELoss()(current_q_values.squeeze(), target_q_values)
        
        # Optimize
        self.optimizer.zero_grad()
        loss.backward()
        self.optimizer.step()
        
        self.losses.append(loss.item())
        self.steps += 1
        
        # Update target network
        if self.steps % TARGET_UPDATE == 0:
            self.target_network.load_state_dict(self.q_network.state_dict())
            
        # Decay epsilon
        self.epsilon = max(EPSILON_END, self.epsilon * EPSILON_DECAY)
        
    def save(self, filepath):
        """Save model and training stats"""
        torch.save({
            'q_network_state': self.q_network.state_dict(),
            'target_network_state': self.target_network.state_dict(),
            'optimizer_state': self.optimizer.state_dict(),
            'epsilon': self.epsilon,
            'steps': self.steps,
            'episode_rewards': self.episode_rewards,
            'episode_wins': self.episode_wins,
            'losses': self.losses
        }, filepath)
        
    def load(self, filepath):
        """Load model and training stats"""
        checkpoint = torch.load(filepath, map_location=self.device)
        self.q_network.load_state_dict(checkpoint['q_network_state'])
        self.target_network.load_state_dict(checkpoint['target_network_state'])
        self.optimizer.load_state_dict(checkpoint['optimizer_state'])
        self.epsilon = checkpoint['epsilon']
        self.steps = checkpoint['steps']
        self.episode_rewards = checkpoint['episode_rewards']
        self.episode_wins = checkpoint['episode_wins']
        self.losses = checkpoint['losses']

class AIGameEnvironment:
    """Game environment for AI training"""
    def __init__(self, render=False, fps=0):
        self.render = render
        self.fps = fps
        self.game = None
        self.reset()
        
    def reset(self):
        """Reset the game environment"""
        if self.game:
            pygame.quit()
        
        pygame.init()
        self.game = Game()
        # Override game settings for training
        self.game.reset_game()
        return self.get_game_state()
        
    def get_game_state(self):
        """Get current game state"""
        return {
            'player': self.game.player1,
            'opponent': self.game.player2,
            'arrows': self.game.arrows,
            'obstacles': self.game.obstacles,
            'meteors': self.game.meteors,
            'arena': self.game.arena_rect
        }
        
    def step(self, action1, action2=None):
        """Execute actions and return new state, rewards, done"""
        # Convert actions to key presses
        keys = [False] * 512  # pygame key array size
        
        # Player 1 controls (AI)
        if action1 == 1:  # Up
            keys[pygame.K_w] = True
        elif action1 == 2:  # Down
            keys[pygame.K_s] = True
        elif action1 == 3:  # Left
            keys[pygame.K_a] = True
        elif action1 == 4:  # Right
            keys[pygame.K_d] = True
        elif action1 == 5:  # Shoot
            keys[pygame.K_e] = True
        elif action1 == 6:  # Dash
            keys[pygame.K_q] = True
            
        # Player 2 controls (can be AI or random)
        if action2 is not None:
            if action2 == 1:  # Up
                keys[pygame.K_UP] = True
            elif action2 == 2:  # Down
                keys[pygame.K_DOWN] = True
            elif action2 == 3:  # Left
                keys[pygame.K_LEFT] = True
            elif action2 == 4:  # Right
                keys[pygame.K_RIGHT] = True
            elif action2 == 5:  # Shoot
                keys[pygame.K_RSHIFT] = True
            elif action2 == 6:  # Dash
                keys[pygame.K_PERIOD] = True
        else:
            # Random opponent
            if random.random() < 0.3:
                keys[random.choice([pygame.K_UP, pygame.K_DOWN, 
                                   pygame.K_LEFT, pygame.K_RIGHT])] = True
            if random.random() < 0.1:
                keys[pygame.K_RSHIFT] = True
            if random.random() < 0.05:
                keys[pygame.K_PERIOD] = True
                
        # Store old health values
        old_p1_health = self.game.player1.health
        old_p2_health = self.game.player2.health
        old_p1_score = self.game.player1.score
        old_p2_score = self.game.player2.score
        
        # Update game
        self.game.update_with_keys(keys)
        
        if self.render:
            self.game.draw()
            pygame.display.flip()
            if self.fps > 0:
                self.game.clock.tick(self.fps)
                
        # Calculate rewards
        reward1 = self.calculate_reward(1, old_p1_health, old_p2_health, 
                                       old_p1_score, old_p2_score)
        reward2 = self.calculate_reward(2, old_p1_health, old_p2_health,
                                       old_p1_score, old_p2_score)
        
        # Check if game is done
        done = self.game.game_over or self.game.round_win_timer > 0
        
        return self.get_game_state(), (reward1, reward2), done
        
    def calculate_reward(self, player_id, old_p1_health, old_p2_health,
                        old_p1_score, old_p2_score):
        """Calculate reward for a player"""
        reward = 0
        
        if player_id == 1:
            player = self.game.player1
            opponent = self.game.player2
            old_health = old_p1_health
            old_opp_health = old_p2_health
            old_score = old_p1_score
            old_opp_score = old_p2_score
        else:
            player = self.game.player2
            opponent = self.game.player1
            old_health = old_p2_health
            old_opp_health = old_p1_health
            old_score = old_p2_score
            old_opp_score = old_p1_score
            
        # Health changes
        if opponent.health < old_opp_health:
            reward += 100  # Hit opponent
        if player.health < old_health:
            reward -= 100  # Got hit
            
        # Score changes
        if player.score > old_score:
            reward += 500  # Won round
        if opponent.score > old_opp_score:
            reward -= 500  # Lost round
            
        # Game over
        if self.game.game_over:
            if self.game.winner == player:
                reward += 1000  # Won game
            else:
                reward -= 1000  # Lost game
                
        # Distance reward (encourage aggression)
        dist = np.sqrt((player.x - opponent.x)**2 + (player.y - opponent.y)**2)
        if dist < 200:
            reward += 10
        elif dist > 400:
            reward -= 5
            
        # Survival reward
        reward += 1
        
        # Idle penalty
        if player.idle_time > 60:
            reward -= 2
            
        return reward

def train_ai(episodes=50000):
    """Main training loop"""
    print("🤖 Starting AI Training...")
    print(f"Device: {'CUDA' if torch.cuda.is_available() else 'CPU'}")
    
    # Create environment and agents
    env = AIGameEnvironment(render=False)
    agent1 = AIAgent(player_id=1)
    agent2 = AIAgent(player_id=2)
    
    # Training stats
    episode_rewards1 = []
    episode_rewards2 = []
    wins1 = 0
    wins2 = 0
    
    # Create save directory
    os.makedirs("ai_models", exist_ok=True)
    os.makedirs("ai_recordings", exist_ok=True)
    
    for episode in range(episodes):
        state = env.reset()
        state1 = agent1.get_state(state)
        state2 = agent2.get_state({**state, 'player': state['opponent'], 
                                  'opponent': state['player']})
        
        episode_reward1 = 0
        episode_reward2 = 0
        steps = 0
        max_steps = 3000  # Max steps per episode
        
        while steps < max_steps:
            # Select actions
            action1 = agent1.select_action(state1)
            action2 = agent2.select_action(state2)
            
            # Execute actions
            next_state, rewards, done = env.step(action1, action2)
            reward1, reward2 = rewards
            
            # Get next states
            next_state1 = agent1.get_state(next_state)
            next_state2 = agent2.get_state({**next_state, 
                                           'player': next_state['opponent'],
                                           'opponent': next_state['player']})
            
            # Store transitions
            agent1.memory.push(state1, action1, reward1, next_state1, done)
            agent2.memory.push(state2, action2, reward2, next_state2, done)
            
            # Train agents
            agent1.train_step()
            agent2.train_step()
            
            # Update states
            state1 = next_state1
            state2 = next_state2
            episode_reward1 += reward1
            episode_reward2 += reward2
            steps += 1
            
            if done:
                if env.game.winner == env.game.player1:
                    wins1 += 1
                else:
                    wins2 += 1
                break
                
        # Record statistics
        episode_rewards1.append(episode_reward1)
        episode_rewards2.append(episode_reward2)
        agent1.episode_rewards.append(episode_reward1)
        agent2.episode_rewards.append(episode_reward2)
        
        # Print progress
        if episode % 100 == 0:
            avg_reward1 = np.mean(episode_rewards1[-100:])
            avg_reward2 = np.mean(episode_rewards2[-100:])
            print(f"Episode {episode}/{episodes}")
            print(f"  Agent1: Avg Reward={avg_reward1:.2f}, Wins={wins1}, ε={agent1.epsilon:.3f}")
            print(f"  Agent2: Avg Reward={avg_reward2:.2f}, Wins={wins2}, ε={agent2.epsilon:.3f}")
            
        # Save models
        if episode % SAVE_INTERVAL == 0 and episode > 0:
            agent1.save(f"ai_models/agent1_ep{episode}.pth")
            agent2.save(f"ai_models/agent2_ep{episode}.pth")
            print(f"  ✅ Models saved at episode {episode}")
            
        # Record gameplay
        if episode % RECORD_INTERVAL == 0 and episode > 0:
            print(f"  📹 Recording gameplay at episode {episode}...")
            record_env = AIGameEnvironment(render=True, fps=60)
            record_state = record_env.reset()
            
            frames = []
            for _ in range(300):  # Record 5 seconds at 60 FPS
                state1 = agent1.get_state(record_state)
                state2 = agent2.get_state({**record_state,
                                          'player': record_state['opponent'],
                                          'opponent': record_state['player']})
                
                action1 = agent1.select_action(state1, training=False)
                action2 = agent2.select_action(state2, training=False)
                
                record_state, _, done = record_env.step(action1, action2)
                
                # Capture frame
                surface = pygame.display.get_surface()
                frame = pygame.surfarray.array3d(surface)
                frames.append(frame)
                
                if done:
                    break
                    
            # Save recording
            with open(f"ai_recordings/episode_{episode}.pkl", 'wb') as f:
                pickle.dump(frames, f)
            print(f"  ✅ Recording saved")
            
    # Save final models
    agent1.save("ai_models/agent1_final.pth")
    agent2.save("ai_models/agent2_final.pth")
    
    # Plot training progress
    plt.figure(figsize=(12, 4))
    
    plt.subplot(1, 2, 1)
    plt.plot(agent1.episode_rewards, alpha=0.6, label='Agent 1')
    plt.plot(agent2.episode_rewards, alpha=0.6, label='Agent 2')
    plt.xlabel('Episode')
    plt.ylabel('Total Reward')
    plt.title('Training Progress')
    plt.legend()
    
    plt.subplot(1, 2, 2)
    plt.plot(agent1.losses[-1000:], alpha=0.6, label='Agent 1')
    plt.plot(agent2.losses[-1000:], alpha=0.6, label='Agent 2')
    plt.xlabel('Training Step')
    plt.ylabel('Loss')
    plt.title('Training Loss')
    plt.legend()
    
    plt.tight_layout()
    plt.savefig('ai_models/training_progress.png')
    plt.show()
    
    print("🎉 Training complete!")
    print(f"Final wins - Agent1: {wins1}, Agent2: {wins2}")

if __name__ == "__main__":
    # You can adjust the number of episodes here
    train_ai(episodes=10000)  # Start with 10k for testing