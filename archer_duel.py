import pygame
import math
import random
import time

pygame.init()

# Constants
SCREEN_WIDTH = 1000
SCREEN_HEIGHT = 800
FPS = 60
ARENA_RADIUS = 300
ARENA_CENTER = (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
RED = (220, 50, 50)
BLUE = (50, 100, 220)
YELLOW = (255, 215, 0)
ORANGE = (255, 165, 0)
PURPLE = (147, 0, 211)
GREEN = (50, 220, 50)
DARK_GRAY = (40, 40, 40)
LIGHT_GRAY = (100, 100, 100)
ARENA_COLOR = (30, 30, 40)
BORDER_COLOR = (150, 150, 200)

class Particle:
    def __init__(self, x, y, color, velocity, lifetime=30):
        self.x = x
        self.y = y
        self.color = color
        self.vx, self.vy = velocity
        self.lifetime = lifetime
        self.max_lifetime = lifetime
        self.size = random.randint(2, 5)
        
    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += 0.3  # Gravity
        self.vx *= 0.98  # Friction
        self.lifetime -= 1
        
    def draw(self, screen):
        if self.lifetime > 0:
            alpha = self.lifetime / self.max_lifetime
            size = int(self.size * alpha)
            if size > 0:
                color = (*self.color, int(255 * alpha))
                pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), size)

class Arrow:
    def __init__(self, x, y, angle, owner_color, speed=15):
        self.x = x
        self.y = y
        self.angle = angle
        self.speed = speed
        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed
        self.owner_color = owner_color
        self.trail = []
        self.lifetime = 120
        self.gravity = 0.2
        
    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += self.gravity
        
        # Update angle based on velocity
        self.angle = math.atan2(self.vy, self.vx)
        
        # Add to trail
        self.trail.append((self.x, self.y))
        if len(self.trail) > 10:
            self.trail.pop(0)
            
        self.lifetime -= 1
        
    def draw(self, screen):
        # Draw trail
        for i, pos in enumerate(self.trail):
            alpha = i / len(self.trail)
            size = int(2 * alpha)
            if size > 0:
                pygame.draw.circle(screen, (*self.owner_color, int(100 * alpha)), 
                                 (int(pos[0]), int(pos[1])), size)
        
        # Draw arrow
        arrow_length = 20
        arrow_end_x = self.x - math.cos(self.angle) * arrow_length
        arrow_end_y = self.y - math.sin(self.angle) * arrow_length
        
        pygame.draw.line(screen, self.owner_color, 
                        (self.x, self.y), (arrow_end_x, arrow_end_y), 3)
        
        # Draw arrowhead
        head_angle1 = self.angle + math.pi * 0.8
        head_angle2 = self.angle - math.pi * 0.8
        head_length = 8
        
        head1_x = self.x + math.cos(head_angle1) * head_length
        head1_y = self.y + math.sin(head_angle1) * head_length
        head2_x = self.x + math.cos(head_angle2) * head_length
        head2_y = self.y + math.sin(head_angle2) * head_length
        
        pygame.draw.polygon(screen, self.owner_color, 
                          [(self.x, self.y), (head1_x, head1_y), (head2_x, head2_y)])

class Obstacle:
    def __init__(self, x, y, radius=20):
        self.x = x
        self.y = y
        self.radius = radius
        self.color = LIGHT_GRAY
        self.hit_flash = 0
        
    def draw(self, screen):
        color = WHITE if self.hit_flash > 0 else self.color
        self.hit_flash = max(0, self.hit_flash - 1)
        
        # Draw obstacle with gradient effect
        for i in range(3):
            offset = i * 2
            shade = max(0, self.color[0] - i * 20)
            pygame.draw.circle(screen, (shade, shade, shade + 20), 
                             (int(self.x), int(self.y)), self.radius + 3 - i)
        
        pygame.draw.circle(screen, color, (int(self.x), int(self.y)), self.radius)
        
    def check_collision(self, x, y, radius=5):
        dist = math.sqrt((x - self.x)**2 + (y - self.y)**2)
        return dist < self.radius + radius

class Meteor:
    def __init__(self, target_x, target_y):
        self.start_x = target_x + random.randint(-50, 50)
        self.start_y = -50
        self.target_x = target_x
        self.target_y = target_y
        self.x = self.start_x
        self.y = self.start_y
        self.progress = 0
        self.speed = 0.02
        self.warning_time = 60
        self.particles = []
        
    def update(self):
        if self.warning_time > 0:
            self.warning_time -= 1
            return False
            
        self.progress += self.speed
        self.x = self.start_x + (self.target_x - self.start_x) * self.progress
        self.y = self.start_y + (self.target_y - self.start_y) * self.progress
        
        # Add fire particles
        for _ in range(3):
            vx = random.uniform(-2, 2)
            vy = random.uniform(-2, 0)
            color = random.choice([ORANGE, RED, YELLOW])
            self.particles.append(Particle(self.x, self.y, color, (vx, vy), 20))
        
        # Update particles
        self.particles = [p for p in self.particles if p.lifetime > 0]
        for p in self.particles:
            p.update()
            
        return self.progress >= 1
        
    def draw(self, screen):
        if self.warning_time > 0:
            # Draw warning circle
            if self.warning_time % 10 < 5:
                pygame.draw.circle(screen, RED, (int(self.target_x), int(self.target_y)), 
                                 30, 3)
                # Draw warning X
                size = 20
                pygame.draw.line(screen, RED, 
                               (self.target_x - size, self.target_y - size),
                               (self.target_x + size, self.target_y + size), 3)
                pygame.draw.line(screen, RED, 
                               (self.target_x - size, self.target_y + size),
                               (self.target_x + size, self.target_y - size), 3)
        else:
            # Draw particles
            for p in self.particles:
                p.draw(screen)
                
            # Draw meteor
            size = 20 + int(self.progress * 10)
            pygame.draw.circle(screen, ORANGE, (int(self.x), int(self.y)), size)
            pygame.draw.circle(screen, YELLOW, (int(self.x), int(self.y)), size - 5)
            pygame.draw.circle(screen, WHITE, (int(self.x), int(self.y)), size - 10)

class Player:
    def __init__(self, start_x, start_y, color, name, controls):
        self.x = start_x
        self.y = start_y
        self.vx = 0
        self.vy = 0
        self.color = color
        self.light_color = tuple(min(255, c + 50) for c in color)
        self.name = name
        self.controls = controls
        self.radius = 20
        self.speed = 5
        self.health = 3
        self.score = 0
        self.dash_cooldown = 0
        self.dash_active = False
        self.shoot_cooldown = 0
        self.idle_time = 0
        self.last_x = start_x
        self.last_y = start_y
        self.invulnerable = 0
        self.hit_flash = 0
        self.particles = []
        self.facing_angle = 0
        
    def update(self, keys, obstacles, other_player):
        # Store old position
        old_x = self.x
        old_y = self.y
        
        # Movement
        move_x = 0
        move_y = 0
        
        if keys[self.controls['left']]:
            move_x = -1
        if keys[self.controls['right']]:
            move_x = 1
        if keys[self.controls['up']]:
            move_y = -1
        if keys[self.controls['down']]:
            move_y = 1
            
        # Normalize diagonal movement
        if move_x != 0 and move_y != 0:
            move_x *= 0.707
            move_y *= 0.707
            
        # Apply movement
        if move_x != 0 or move_y != 0:
            self.idle_time = 0
            # Update facing angle
            self.facing_angle = math.atan2(move_y, move_x)
            
            # Apply speed (with dash boost if active)
            speed_multiplier = 3 if self.dash_active else 1
            self.vx = move_x * self.speed * speed_multiplier
            self.vy = move_y * self.speed * speed_multiplier
        else:
            # Friction
            self.vx *= 0.8
            self.vy *= 0.8
            self.idle_time += 1
            
        # Apply velocity
        new_x = self.x + self.vx
        new_y = self.y + self.vy
        
        # Check if new position is within arena
        dist_from_center = math.sqrt((new_x - ARENA_CENTER[0])**2 + 
                                    (new_y - ARENA_CENTER[1])**2)
        
        if dist_from_center < ARENA_RADIUS - self.radius:
            # Check collision with obstacles
            can_move = True
            for obstacle in obstacles:
                if obstacle.check_collision(new_x, new_y, self.radius):
                    can_move = False
                    break
                    
            # Check collision with other player
            if other_player:
                dist_to_other = math.sqrt((new_x - other_player.x)**2 + 
                                        (new_y - other_player.y)**2)
                if dist_to_other < self.radius + other_player.radius:
                    can_move = False
                    
            if can_move:
                self.x = new_x
                self.y = new_y
        else:
            # Bounce off arena edge
            self.vx *= -0.5
            self.vy *= -0.5
            
        # Dash
        if keys[self.controls['dash']] and self.dash_cooldown <= 0:
            self.dash_active = True
            self.dash_cooldown = 120
            # Create dash particles
            for _ in range(10):
                vx = random.uniform(-3, 3)
                vy = random.uniform(-3, 3)
                self.particles.append(Particle(self.x, self.y, self.light_color, (vx, vy)))
                
        # Update dash
        if self.dash_active and self.dash_cooldown < 110:
            self.dash_active = False
            
        self.dash_cooldown = max(0, self.dash_cooldown - 1)
        self.shoot_cooldown = max(0, self.shoot_cooldown - 1)
        self.invulnerable = max(0, self.invulnerable - 1)
        self.hit_flash = max(0, self.hit_flash - 1)
        
        # Update particles
        self.particles = [p for p in self.particles if p.lifetime > 0]
        for p in self.particles:
            p.update()
            
    def shoot(self, target_x, target_y):
        if self.shoot_cooldown <= 0:
            self.shoot_cooldown = 30
            # Calculate angle to target
            angle = math.atan2(target_y - self.y, target_x - self.x)
            # Add some spread
            angle += random.uniform(-0.1, 0.1)
            return Arrow(self.x, self.y, angle, self.color)
        return None
        
    def take_damage(self):
        if self.invulnerable <= 0:
            self.health -= 1
            self.invulnerable = 90
            self.hit_flash = 20
            # Create hit particles
            for _ in range(15):
                vx = random.uniform(-5, 5)
                vy = random.uniform(-5, 5)
                self.particles.append(Particle(self.x, self.y, RED, (vx, vy)))
            return True
        return False
        
    def draw(self, screen):
        # Draw particles
        for p in self.particles:
            p.draw(screen)
            
        # Draw player
        color = WHITE if self.hit_flash > 0 else self.color
        if self.invulnerable > 0 and self.invulnerable % 10 < 5:
            return  # Flashing effect
            
        # Draw player shadow
        pygame.draw.circle(screen, (20, 20, 20), 
                         (int(self.x + 5), int(self.y + 5)), self.radius)
        
        # Draw player circle with gradient
        pygame.draw.circle(screen, color, (int(self.x), int(self.y)), self.radius)
        pygame.draw.circle(screen, self.light_color, 
                         (int(self.x), int(self.y)), self.radius - 3)
        
        # Draw direction indicator (small arrow)
        indicator_dist = 25
        indicator_x = self.x + math.cos(self.facing_angle) * indicator_dist
        indicator_y = self.y + math.sin(self.facing_angle) * indicator_dist
        pygame.draw.line(screen, WHITE, (int(self.x), int(self.y)), 
                        (int(indicator_x), int(indicator_y)), 2)
        
        # Draw cooldown indicators
        if self.dash_cooldown > 0:
            cooldown_percent = self.dash_cooldown / 120
            bar_width = 30
            bar_height = 4
            bar_x = self.x - bar_width // 2
            bar_y = self.y - self.radius - 10
            pygame.draw.rect(screen, DARK_GRAY, 
                           (bar_x, bar_y, bar_width, bar_height))
            pygame.draw.rect(screen, PURPLE, 
                           (bar_x, bar_y, bar_width * (1 - cooldown_percent), bar_height))

class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Archer Duel - Free Movement Arena")
        self.clock = pygame.time.Clock()
        self.font_large = pygame.font.Font(None, 72)
        self.font_medium = pygame.font.Font(None, 48)
        self.font_small = pygame.font.Font(None, 36)
        self.reset_game()
        
    def reset_game(self):
        controls1 = {'left': pygame.K_a, 'right': pygame.K_d, 
                    'up': pygame.K_w, 'down': pygame.K_s,
                    'shoot': pygame.K_SPACE, 'dash': pygame.K_LSHIFT}
        controls2 = {'left': pygame.K_LEFT, 'right': pygame.K_RIGHT, 
                    'up': pygame.K_UP, 'down': pygame.K_DOWN,
                    'shoot': pygame.K_RCTRL, 'dash': pygame.K_RSHIFT}
        
        # Place players on opposite sides
        self.player1 = Player(ARENA_CENTER[0] - 150, ARENA_CENTER[1], 
                             BLUE, "Player 1", controls1)
        self.player2 = Player(ARENA_CENTER[0] + 150, ARENA_CENTER[1], 
                             RED, "Player 2", controls2)
        self.arrows = []
        self.meteors = []
        self.particles = []
        self.obstacles = self.create_obstacles()
        self.game_over = False
        self.winner = None
        self.round_win_timer = 0
        
    def create_obstacles(self):
        obstacles = []
        # Create obstacles in strategic positions inside the arena
        positions = [
            (ARENA_CENTER[0], ARENA_CENTER[1] - 120),  # Top
            (ARENA_CENTER[0], ARENA_CENTER[1] + 120),  # Bottom
            (ARENA_CENTER[0] - 100, ARENA_CENTER[1] - 60),  # Top-left
            (ARENA_CENTER[0] + 100, ARENA_CENTER[1] - 60),  # Top-right
            (ARENA_CENTER[0] - 100, ARENA_CENTER[1] + 60),  # Bottom-left
            (ARENA_CENTER[0] + 100, ARENA_CENTER[1] + 60),  # Bottom-right
        ]
        
        for x, y in positions:
            # Make sure obstacle is within arena
            dist_from_center = math.sqrt((x - ARENA_CENTER[0])**2 + 
                                        (y - ARENA_CENTER[1])**2)
            if dist_from_center < ARENA_RADIUS - 30:
                obstacles.append(Obstacle(x, y, 25))
                
        return obstacles
        
    def check_arrow_collisions(self):
        for arrow in self.arrows[:]:
            # Check collision with players
            dist1 = math.sqrt((arrow.x - self.player1.x)**2 + 
                            (arrow.y - self.player1.y)**2)
            dist2 = math.sqrt((arrow.x - self.player2.x)**2 + 
                            (arrow.y - self.player2.y)**2)
            
            if dist1 < self.player1.radius and arrow.owner_color != self.player1.color:
                if self.player1.take_damage():
                    self.arrows.remove(arrow)
                    if self.player1.health <= 0:
                        self.player2.score += 1
                        self.round_win_timer = 120
                        
            elif dist2 < self.player2.radius and arrow.owner_color != self.player2.color:
                if self.player2.take_damage():
                    self.arrows.remove(arrow)
                    if self.player2.health <= 0:
                        self.player1.score += 1
                        self.round_win_timer = 120
                        
            # Check collision with obstacles
            for obstacle in self.obstacles:
                if obstacle.check_collision(arrow.x, arrow.y):
                    obstacle.hit_flash = 10
                    if arrow in self.arrows:
                        self.arrows.remove(arrow)
                        # Create impact particles
                        for _ in range(5):
                            vx = random.uniform(-3, 3)
                            vy = random.uniform(-3, 3)
                            self.particles.append(Particle(arrow.x, arrow.y, 
                                                         arrow.owner_color, (vx, vy)))
                    break
                    
            # Check if arrow is out of bounds
            dist_from_center = math.sqrt((arrow.x - ARENA_CENTER[0])**2 + 
                                        (arrow.y - ARENA_CENTER[1])**2)
            if (dist_from_center > ARENA_RADIUS + 50 or 
                arrow.lifetime <= 0 or
                arrow.x < -50 or arrow.x > SCREEN_WIDTH + 50 or
                arrow.y < -50 or arrow.y > SCREEN_HEIGHT + 50):
                if arrow in self.arrows:
                    self.arrows.remove(arrow)
                    
    def check_meteor_collisions(self):
        for meteor in self.meteors[:]:
            if meteor.update():
                # Check collision with players
                dist1 = math.sqrt((meteor.x - self.player1.x)**2 + 
                                (meteor.y - self.player1.y)**2)
                dist2 = math.sqrt((meteor.x - self.player2.x)**2 + 
                                (meteor.y - self.player2.y)**2)
                
                if dist1 < 40:
                    self.player1.take_damage()
                if dist2 < 40:
                    self.player2.take_damage()
                    
                # Create explosion
                for _ in range(30):
                    vx = random.uniform(-8, 8)
                    vy = random.uniform(-8, 8)
                    color = random.choice([ORANGE, RED, YELLOW])
                    self.particles.append(Particle(meteor.x, meteor.y, color, (vx, vy), 40))
                    
                self.meteors.remove(meteor)
                
    def update(self):
        keys = pygame.key.get_pressed()
        
        # Update players
        self.player1.update(keys, self.obstacles, self.player2)
        self.player2.update(keys, self.obstacles, self.player1)
        
        # Shooting
        if keys[self.player1.controls['shoot']]:
            arrow = self.player1.shoot(self.player2.x, self.player2.y)
            if arrow:
                self.arrows.append(arrow)
                
        if keys[self.player2.controls['shoot']]:
            arrow = self.player2.shoot(self.player1.x, self.player1.y)
            if arrow:
                self.arrows.append(arrow)
                
        # Update arrows
        for arrow in self.arrows:
            arrow.update()
            
        # Update meteors
        for meteor in self.meteors:
            meteor.draw(self.screen)
            
        # Check for camping
        if self.player1.idle_time > 180:  # 3 seconds at 60 FPS
            self.meteors.append(Meteor(self.player1.x, self.player1.y))
            self.player1.idle_time = 0
            
        if self.player2.idle_time > 180:
            self.meteors.append(Meteor(self.player2.x, self.player2.y))
            self.player2.idle_time = 0
            
        # Update particles
        self.particles = [p for p in self.particles if p.lifetime > 0]
        for p in self.particles:
            p.update()
            
        # Check collisions
        self.check_arrow_collisions()
        self.check_meteor_collisions()
        
        # Check win condition
        if self.player1.score >= 5:
            self.game_over = True
            self.winner = self.player1
        elif self.player2.score >= 5:
            self.game_over = True
            self.winner = self.player2
            
        # Handle round win
        if self.round_win_timer > 0:
            self.round_win_timer -= 1
            if self.round_win_timer == 0:
                self.reset_round()
                
    def reset_round(self):
        # Reset player positions
        self.player1.x = ARENA_CENTER[0] - 150
        self.player1.y = ARENA_CENTER[1]
        self.player2.x = ARENA_CENTER[0] + 150
        self.player2.y = ARENA_CENTER[1]
        
        # Reset velocities
        self.player1.vx = 0
        self.player1.vy = 0
        self.player2.vx = 0
        self.player2.vy = 0
        
        # Reset health and timers
        self.player1.health = 3
        self.player2.health = 3
        self.player1.idle_time = 0
        self.player2.idle_time = 0
        self.player1.dash_cooldown = 0
        self.player2.dash_cooldown = 0
        
        # Clear projectiles
        self.arrows.clear()
        self.meteors.clear()
        self.particles.clear()
        
    def draw(self):
        # Background
        self.screen.fill(BLACK)
        
        # Draw stars in background
        random.seed(42)  # Fixed seed for consistent stars
        for _ in range(100):
            x = random.randint(0, SCREEN_WIDTH)
            y = random.randint(0, SCREEN_HEIGHT)
            pygame.draw.circle(self.screen, WHITE, (x, y), 1)
        random.seed()  # Reset seed
        
        # Draw arena
        pygame.draw.circle(self.screen, ARENA_COLOR, ARENA_CENTER, ARENA_RADIUS)
        pygame.draw.circle(self.screen, BORDER_COLOR, ARENA_CENTER, ARENA_RADIUS, 5)
        
        # Draw grid pattern in arena
        for i in range(8):
            angle = math.pi * 2 * i / 8
            end_x = ARENA_CENTER[0] + math.cos(angle) * ARENA_RADIUS
            end_y = ARENA_CENTER[1] + math.sin(angle) * ARENA_RADIUS
            pygame.draw.line(self.screen, (40, 40, 50), ARENA_CENTER, 
                           (end_x, end_y), 1)
            
        for i in range(1, 4):
            radius = ARENA_RADIUS * i / 3
            pygame.draw.circle(self.screen, (40, 40, 50), ARENA_CENTER, 
                             int(radius), 1)
        
        # Draw obstacles
        for obstacle in self.obstacles:
            obstacle.draw(self.screen)
            
        # Draw particles
        for p in self.particles:
            p.draw(self.screen)
            
        # Draw arrows
        for arrow in self.arrows:
            arrow.draw(self.screen)
            
        # Draw meteors
        for meteor in self.meteors:
            meteor.draw(self.screen)
            
        # Draw players
        self.player1.draw(self.screen)
        self.player2.draw(self.screen)
        
        # Draw UI
        self.draw_ui()
        
        # Draw round win message
        if self.round_win_timer > 60:
            winner_text = "Player 1 Scores!" if self.player2.health <= 0 else "Player 2 Scores!"
            text = self.font_medium.render(winner_text, True, YELLOW)
            text_rect = text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
            self.screen.blit(text, text_rect)
            
    def draw_ui(self):
        # Player 1 UI
        score_text = self.font_small.render(f"Player 1: {self.player1.score}", 
                                           True, self.player1.color)
        self.screen.blit(score_text, (20, 20))
        
        # Health bars
        for i in range(3):
            color = self.player1.color if i < self.player1.health else DARK_GRAY
            pygame.draw.circle(self.screen, color, (30 + i * 25, 60), 8)
            
        # Player 2 UI
        score_text = self.font_small.render(f"Player 2: {self.player2.score}", 
                                           True, self.player2.color)
        self.screen.blit(score_text, (SCREEN_WIDTH - 200, 20))
        
        for i in range(3):
            color = self.player2.color if i < self.player2.health else DARK_GRAY
            pygame.draw.circle(self.screen, color, 
                             (SCREEN_WIDTH - 80 + i * 25, 60), 8)
            
        # Controls
        controls_y = SCREEN_HEIGHT - 100
        control_text = self.font_small.render("P1: WASD Move, Space Shoot, LShift Dash", 
                                             True, WHITE)
        self.screen.blit(control_text, (20, controls_y))
        
        control_text = self.font_small.render("P2: Arrows Move, RCtrl Shoot, RShift Dash", 
                                             True, WHITE)
        self.screen.blit(control_text, (SCREEN_WIDTH - 420, controls_y))
        
        # Game title
        title = self.font_medium.render("ARCHER DUEL", True, WHITE)
        title_rect = title.get_rect(center=(SCREEN_WIDTH // 2, 40))
        self.screen.blit(title, title_rect)
        
    def draw_game_over(self):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        overlay.set_alpha(128)
        overlay.fill(BLACK)
        self.screen.blit(overlay, (0, 0))
        
        winner_text = self.font_large.render(f"{self.winner.name} Wins!", 
                                            True, self.winner.color)
        winner_rect = winner_text.get_rect(center=(SCREEN_WIDTH // 2, 
                                                   SCREEN_HEIGHT // 2 - 50))
        self.screen.blit(winner_text, winner_rect)
        
        final_score = self.font_medium.render(
            f"Final Score: {self.player1.score} - {self.player2.score}", 
            True, WHITE)
        score_rect = final_score.get_rect(center=(SCREEN_WIDTH // 2, 
                                                  SCREEN_HEIGHT // 2 + 20))
        self.screen.blit(final_score, score_rect)
        
        restart_text = self.font_small.render("Press SPACE to play again or ESC to quit", 
                                             True, WHITE)
        restart_rect = restart_text.get_rect(center=(SCREEN_WIDTH // 2, 
                                                     SCREEN_HEIGHT // 2 + 80))
        self.screen.blit(restart_text, restart_rect)
        
    def run(self):
        running = True
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key == pygame.K_SPACE and self.game_over:
                        self.reset_game()
                        
            if not self.game_over:
                self.update()
                
            self.draw()
            
            if self.game_over:
                self.draw_game_over()
                
            pygame.display.flip()
            self.clock.tick(FPS)
            
        pygame.quit()

if __name__ == "__main__":
    game = Game()
    game.run()