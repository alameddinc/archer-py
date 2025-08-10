import pygame
import random
import math
import numpy as np
from archer_arena import Game

# Simple AI training without torch dependency
class SimpleAI:
    def __init__(self, player_id):
        self.player_id = player_id
        self.learning_rate = 0.1
        self.exploration_rate = 0.3
        self.wins = 0
        self.losses = 0
        
    def get_state(self, player, opponent):
        """Get simplified state"""
        # Distance to opponent
        dist = math.sqrt((player.x - opponent.x)**2 + (player.y - opponent.y)**2)
        # Angle to opponent
        angle = math.atan2(opponent.y - player.y, opponent.x - player.x)
        # Health difference
        health_diff = player.health - opponent.health
        
        return {
            'distance': dist,
            'angle': angle,
            'health_diff': health_diff,
            'player_health': player.health,
            'opponent_health': opponent.health,
            'dash_ready': player.dash_cooldown == 0,
            'shoot_ready': player.shoot_cooldown == 0
        }
        
    def choose_action(self, state):
        """Choose action based on state"""
        actions = []
        
        # Exploration vs exploitation
        if random.random() < self.exploration_rate:
            return random.randint(0, 6)
            
        # Simple strategy
        dist = state['distance']
        angle = state['angle']
        
        # If far away, move closer
        if dist > 300:
            # Move towards opponent
            if abs(angle) < math.pi/4:  # Right
                actions.append(4)
            elif abs(angle - math.pi) < math.pi/4:  # Left
                actions.append(3)
            elif angle > 0 and angle < 3*math.pi/4:  # Down
                actions.append(2)
            else:  # Up
                actions.append(1)
                
        # If close, shoot or dash
        elif dist < 200:
            if state['shoot_ready']:
                actions.append(5)  # Shoot
            if state['dash_ready'] and dist < 100:
                actions.append(6)  # Dash
                
        # Default to shooting if ready
        if state['shoot_ready'] and not actions:
            actions.append(5)
            
        # Random movement if nothing else
        if not actions:
            actions = [1, 2, 3, 4]
            
        return random.choice(actions)

def train_simple_ai(episodes=100):
    """Train AI without neural networks"""
    print("🤖 Starting Simple AI Training...")
    
    # Initialize pygame
    pygame.init()
    
    # Create AIs
    ai1 = SimpleAI(1)
    ai2 = SimpleAI(2)
    
    # Statistics
    episode_results = []
    
    for episode in range(episodes):
        # Create new game
        game = Game()
        game.reset_game()
        
        steps = 0
        max_steps = 3000
        
        while steps < max_steps and not game.game_over:
            # Get states
            state1 = ai1.get_state(game.player1, game.player2)
            state2 = ai2.get_state(game.player2, game.player1)
            
            # Choose actions
            action1 = ai1.choose_action(state1)
            action2 = ai2.choose_action(state2)
            
            # Create mock keys dictionary
            keys = {}
            # Initialize all keys to False
            for key in [pygame.K_w, pygame.K_a, pygame.K_s, pygame.K_d, pygame.K_e, pygame.K_q,
                       pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT, 
                       pygame.K_RSHIFT, pygame.K_PERIOD]:
                keys[key] = False
            
            # Player 1 actions
            if action1 == 1:
                keys[pygame.K_w] = True
            elif action1 == 2:
                keys[pygame.K_s] = True
            elif action1 == 3:
                keys[pygame.K_a] = True
            elif action1 == 4:
                keys[pygame.K_d] = True
            elif action1 == 5:
                keys[pygame.K_e] = True
            elif action1 == 6:
                keys[pygame.K_q] = True
                
            # Player 2 actions
            if action2 == 1:
                keys[pygame.K_UP] = True
            elif action2 == 2:
                keys[pygame.K_DOWN] = True
            elif action2 == 3:
                keys[pygame.K_LEFT] = True
            elif action2 == 4:
                keys[pygame.K_RIGHT] = True
            elif action2 == 5:
                keys[pygame.K_RSHIFT] = True
            elif action2 == 6:
                keys[pygame.K_PERIOD] = True
                
            # Convert dict to list-like object for game
            class KeyState:
                def __init__(self, key_dict):
                    self.keys = key_dict
                def __getitem__(self, key):
                    return self.keys.get(key, False)
                    
            keys = KeyState(keys)
                
            # Update game
            game.update_with_keys(keys)
            
            # Check for round end
            if game.round_win_timer > 0:
                game.round_win_timer = 0  # Skip animation
                game.reset_round()
                
            steps += 1
            
        # Record results
        if game.player1.score > game.player2.score:
            ai1.wins += 1
            ai2.losses += 1
            winner = "AI1"
        else:
            ai2.wins += 1
            ai1.losses += 1
            winner = "AI2"
            
        episode_results.append(winner)
        
        # Adjust exploration rate
        ai1.exploration_rate *= 0.995
        ai2.exploration_rate *= 0.995
        
        # Print progress
        if episode % 10 == 0:
            print(f"Episode {episode}/{episodes}")
            print(f"  AI1: Wins={ai1.wins}, Exploration={ai1.exploration_rate:.3f}")
            print(f"  AI2: Wins={ai2.wins}, Exploration={ai2.exploration_rate:.3f}")
            print(f"  Last 10 games: {episode_results[-10:]}")
            
    print("\n🎉 Training Complete!")
    print(f"Final Results: AI1={ai1.wins} wins, AI2={ai2.wins} wins")
    
    # Save the trained AIs for later use
    return ai1, ai2

def watch_ai_game(ai1, ai2):
    """Watch a game between two trained AIs"""
    print("🎮 Starting AI vs AI Exhibition Match...")
    
    game = Game()
    game.reset_game()
    clock = pygame.time.Clock()
    
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                    
        if not game.game_over:
            # Get states
            state1 = ai1.get_state(game.player1, game.player2)
            state2 = ai2.get_state(game.player2, game.player1)
            
            # Choose actions
            action1 = ai1.choose_action(state1)
            action2 = ai2.choose_action(state2)
            
            # Create mock keys dictionary
            keys = {}
            # Initialize all keys to False
            for key in [pygame.K_w, pygame.K_a, pygame.K_s, pygame.K_d, pygame.K_e, pygame.K_q,
                       pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT, 
                       pygame.K_RSHIFT, pygame.K_PERIOD]:
                keys[key] = False
            
            # Player 1 actions
            if action1 == 1:
                keys[pygame.K_w] = True
            elif action1 == 2:
                keys[pygame.K_s] = True
            elif action1 == 3:
                keys[pygame.K_a] = True
            elif action1 == 4:
                keys[pygame.K_d] = True
            elif action1 == 5:
                keys[pygame.K_e] = True
            elif action1 == 6:
                keys[pygame.K_q] = True
                
            # Player 2 actions
            if action2 == 1:
                keys[pygame.K_UP] = True
            elif action2 == 2:
                keys[pygame.K_DOWN] = True
            elif action2 == 3:
                keys[pygame.K_LEFT] = True
            elif action2 == 4:
                keys[pygame.K_RIGHT] = True
            elif action2 == 5:
                keys[pygame.K_RSHIFT] = True
            elif action2 == 6:
                keys[pygame.K_PERIOD] = True
                
            # Convert dict to list-like object for game
            class KeyState:
                def __init__(self, key_dict):
                    self.keys = key_dict
                def __getitem__(self, key):
                    return self.keys.get(key, False)
                    
            keys = KeyState(keys)
                
            # Update game
            game.update_with_keys(keys)
            
        # Draw game
        game.draw()
        
        if game.game_over:
            game.draw_game_over()
            
        pygame.display.flip()
        clock.tick(60)
        
    pygame.quit()

if __name__ == "__main__":
    import sys
    
    # Train AIs
    ai1, ai2 = train_simple_ai(episodes=50)
    
    # Auto-watch if running without input
    print("\n🎮 Starting AI Exhibition Match...")
    watch_ai_game(ai1, ai2)