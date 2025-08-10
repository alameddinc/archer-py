import pygame
import math
import random

pygame.init()

# Constants
SCREEN_WIDTH = 1200
SCREEN_HEIGHT = 800
FPS = 60
ARENA_SIZE = 600
ARENA_LEFT = (SCREEN_WIDTH - ARENA_SIZE) // 2
ARENA_TOP = (SCREEN_HEIGHT - ARENA_SIZE) // 2 + 50

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
RED = (255, 60, 60)
BLUE = (60, 120, 255)
YELLOW = (255, 230, 0)
ORANGE = (255, 140, 0)
PURPLE = (180, 0, 255)
GREEN = (60, 255, 60)
DARK_GRAY = (30, 30, 30)
GRAY = (60, 60, 60)
LIGHT_GRAY = (120, 120, 120)
ARENA_COLOR = (40, 45, 55)
BORDER_COLOR = (100, 120, 180)
GROUND_COLOR = (35, 40, 50)

class Camera:
    def __init__(self):
        self.shake = 0
        self.shake_intensity = 0
        
    def add_shake(self, intensity=10):
        self.shake = 20
        self.shake_intensity = intensity
        
    def update(self):
        self.shake = max(0, self.shake - 1)
        
    def get_offset(self):
        if self.shake > 0:
            return (random.randint(-self.shake_intensity, self.shake_intensity),
                   random.randint(-self.shake_intensity, self.shake_intensity))
        return (0, 0)

class Particle:
    def __init__(self, x, y, color, velocity, lifetime=30, gravity=0.3):
        self.x = x
        self.y = y
        self.color = color
        self.vx, self.vy = velocity
        self.lifetime = lifetime
        self.max_lifetime = lifetime
        self.size = random.randint(2, 6)
        self.gravity = gravity
        
    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += self.gravity
        self.vx *= 0.96
        self.lifetime -= 1
        
    def draw(self, screen, camera_offset):
        if self.lifetime > 0:
            alpha = self.lifetime / self.max_lifetime
            size = int(self.size * alpha)
            if size > 0:
                x = int(self.x + camera_offset[0])
                y = int(self.y + camera_offset[1])
                # Glow effect
                glow_size = size + 2
                glow_color = tuple(int(c * 0.5) for c in self.color)
                pygame.draw.circle(screen, glow_color, (x, y), glow_size)
                pygame.draw.circle(screen, self.color, (x, y), size)

class Arrow:
    def __init__(self, x, y, angle, owner_color, speed=18):
        self.x = x
        self.y = y
        self.angle = angle
        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed
        self.owner_color = owner_color
        self.trail = []
        self.lifetime = 150
        self.gravity = 0.15
        self.stuck = False
        
    def update(self):
        if not self.stuck:
            self.x += self.vx
            self.y += self.vy
            self.vy += self.gravity
            
            # Update angle based on velocity
            self.angle = math.atan2(self.vy, self.vx)
            
            # Add to trail
            if len(self.trail) < 15:
                self.trail.append((self.x, self.y, self.lifetime))
            else:
                self.trail.pop(0)
                self.trail.append((self.x, self.y, self.lifetime))
                
        self.lifetime -= 1
        
    def draw(self, screen, camera_offset):
        ox, oy = camera_offset
        
        # Draw trail with fade effect
        for i, (tx, ty, _) in enumerate(self.trail):
            alpha = (i + 1) / len(self.trail)
            size = int(3 * alpha)
            if size > 0:
                trail_color = tuple(int(c * alpha) for c in self.owner_color)
                pygame.draw.circle(screen, trail_color, 
                                 (int(tx + ox), int(ty + oy)), size)
        
        # Draw arrow body
        arrow_length = 25
        arrow_end_x = self.x - math.cos(self.angle) * arrow_length
        arrow_end_y = self.y - math.sin(self.angle) * arrow_length
        
        # Arrow shaft with thickness
        pygame.draw.line(screen, self.owner_color, 
                        (self.x + ox, self.y + oy), 
                        (arrow_end_x + ox, arrow_end_y + oy), 4)
        
        # Arrowhead
        head_angle1 = self.angle + 2.5
        head_angle2 = self.angle - 2.5
        head_length = 10
        
        head1_x = self.x + math.cos(head_angle1) * head_length
        head1_y = self.y + math.sin(head_angle1) * head_length
        head2_x = self.x + math.cos(head_angle2) * head_length
        head2_y = self.y + math.sin(head_angle2) * head_length
        
        points = [(self.x + ox, self.y + oy), 
                 (head1_x + ox, head1_y + oy), 
                 (head2_x + ox, head2_y + oy)]
        pygame.draw.polygon(screen, self.owner_color, points)

class Obstacle:
    def __init__(self, x, y, width, height):
        self.rect = pygame.Rect(x, y, width, height)
        self.color = GRAY
        self.highlight_color = LIGHT_GRAY
        self.hit_flash = 0
        self.particles = []
        
    def hit(self):
        self.hit_flash = 15
        # Create impact particles
        for _ in range(5):
            px = self.rect.centerx + random.randint(-self.rect.width//2, self.rect.width//2)
            py = self.rect.centery + random.randint(-self.rect.height//2, self.rect.height//2)
            vx = random.uniform(-2, 2)
            vy = random.uniform(-3, -1)
            self.particles.append(Particle(px, py, LIGHT_GRAY, (vx, vy), 20))
        
    def update(self):
        self.hit_flash = max(0, self.hit_flash - 1)
        self.particles = [p for p in self.particles if p.lifetime > 0]
        for p in self.particles:
            p.update()
        
    def draw(self, screen, camera_offset):
        ox, oy = camera_offset
        
        # Draw particles
        for p in self.particles:
            p.draw(screen, camera_offset)
        
        # Draw obstacle with 3D effect
        rect = pygame.Rect(self.rect.x + ox, self.rect.y + oy, 
                          self.rect.width, self.rect.height)
        
        # Shadow
        shadow_rect = pygame.Rect(rect.x + 3, rect.y + 3, rect.width, rect.height)
        pygame.draw.rect(screen, BLACK, shadow_rect)
        
        # Main body
        color = WHITE if self.hit_flash > 0 else self.color
        pygame.draw.rect(screen, color, rect)
        
        # Top highlight
        highlight_rect = pygame.Rect(rect.x, rect.y, rect.width, 5)
        pygame.draw.rect(screen, self.highlight_color, highlight_rect)
        
        # Side highlight
        side_rect = pygame.Rect(rect.x, rect.y, 5, rect.height)
        pygame.draw.rect(screen, self.highlight_color, side_rect)

class Meteor:
    def __init__(self, target_x, target_y):
        self.start_x = target_x + random.randint(-100, 100)
        self.start_y = -100
        self.target_x = target_x
        self.target_y = target_y
        self.x = self.start_x
        self.y = self.start_y
        self.progress = 0
        self.speed = 0.015
        self.warning_time = 90  # Longer warning
        self.impact_radius = 60  # Larger impact area
        self.particles = []
        
    def update(self):
        if self.warning_time > 0:
            self.warning_time -= 1
            # Create warning particles
            if self.warning_time % 5 == 0:
                angle = random.uniform(0, math.pi * 2)
                dist = random.uniform(0, self.impact_radius)
                px = self.target_x + math.cos(angle) * dist
                py = self.target_y + math.sin(angle) * dist
                vx = random.uniform(-1, 1)
                vy = random.uniform(-2, -0.5)
                color = random.choice([RED, ORANGE])
                self.particles.append(Particle(px, py, color, (vx, vy), 30, 0.1))
            return False
            
        self.progress += self.speed
        self.x = self.start_x + (self.target_x - self.start_x) * self.progress
        self.y = self.start_y + (self.target_y - self.start_y) * self.progress
        
        # Add fire trail
        for _ in range(4):
            vx = random.uniform(-3, 3)
            vy = random.uniform(-2, 2)
            color = random.choice([ORANGE, RED, YELLOW])
            self.particles.append(Particle(self.x, self.y, color, (vx, vy), 25))
        
        # Update particles
        self.particles = [p for p in self.particles if p.lifetime > 0]
        for p in self.particles:
            p.update()
            
        return self.progress >= 1
        
    def draw(self, screen, camera_offset):
        ox, oy = camera_offset
        
        # Draw particles
        for p in self.particles:
            p.draw(screen, camera_offset)
        
        if self.warning_time > 0:
            # Draw warning area
            alpha = abs(math.sin(self.warning_time * 0.1)) * 0.5 + 0.5
            warning_color = (255, 0, 0, int(100 * alpha))
            
            # Draw danger zone circle
            if self.warning_time % 10 < 5:
                pygame.draw.circle(screen, RED, 
                                 (int(self.target_x + ox), int(self.target_y + oy)), 
                                 self.impact_radius, 3)
                # Draw warning symbol
                font = pygame.font.Font(None, 48)
                text = font.render("!", True, RED)
                text_rect = text.get_rect(center=(self.target_x + ox, self.target_y + oy))
                screen.blit(text, text_rect)
        else:
            # Draw meteor
            size = 25 + int(self.progress * 15)
            # Outer glow
            pygame.draw.circle(screen, ORANGE, 
                             (int(self.x + ox), int(self.y + oy)), size + 5)
            # Middle layer
            pygame.draw.circle(screen, YELLOW, 
                             (int(self.x + ox), int(self.y + oy)), size)
            # Core
            pygame.draw.circle(screen, WHITE, 
                             (int(self.x + ox), int(self.y + oy)), size - 8)

class Player:
    def __init__(self, x, y, color, name, controls):
        self.x = x
        self.y = y
        self.vx = 0
        self.vy = 0
        self.color = color
        self.light_color = tuple(min(255, c + 80) for c in color)
        self.dark_color = tuple(max(0, c - 50) for c in color)
        self.name = name
        self.controls = controls
        self.radius = 18
        self.speed = 4
        self.max_speed = 7
        self.acceleration = 0.8
        self.friction = 0.85
        self.health = 3
        self.max_health = 3
        self.score = 0
        self.facing_angle = 0
        self.target_angle = 0
        self.dash_cooldown = 0
        self.dash_velocity = (0, 0)
        self.dash_active = False  # Track if currently dashing
        self.shoot_cooldown = 0
        self.idle_time = 0
        self.invulnerable = 0
        self.hit_flash = 0
        self.particles = []
        self.footstep_timer = 0
        
    def update(self, keys, obstacles, other_player, arena_rect):
        # Movement input
        input_x = 0
        input_y = 0
        
        if keys[self.controls['left']]:
            input_x -= 1
        if keys[self.controls['right']]:
            input_x += 1
        if keys[self.controls['up']]:
            input_y -= 1
        if keys[self.controls['down']]:
            input_y += 1
            
        # Update facing angle based on input
        if input_x != 0 or input_y != 0:
            self.target_angle = math.atan2(input_y, input_x)
            self.idle_time = 0
            
            # Create footstep particles
            self.footstep_timer += 1
            if self.footstep_timer > 8:
                self.footstep_timer = 0
                px = self.x - math.cos(self.facing_angle) * 10
                py = self.y - math.sin(self.facing_angle) * 10
                self.particles.append(Particle(px, py, (100, 100, 100), 
                                              (random.uniform(-0.5, 0.5), 0), 20, 0))
        else:
            self.idle_time += 1
            
        # Smooth angle rotation
        angle_diff = self.target_angle - self.facing_angle
        while angle_diff > math.pi:
            angle_diff -= math.pi * 2
        while angle_diff < -math.pi:
            angle_diff += math.pi * 2
        self.facing_angle += angle_diff * 0.2
        
        # Apply acceleration
        if input_x != 0 or input_y != 0:
            # Normalize diagonal movement
            length = math.sqrt(input_x * input_x + input_y * input_y)
            input_x /= length
            input_y /= length
            
            self.vx += input_x * self.acceleration
            self.vy += input_y * self.acceleration
            
        # Apply dash velocity
        if self.dash_velocity != (0, 0):
            self.vx += self.dash_velocity[0]
            self.vy += self.dash_velocity[1]
            self.dash_velocity = (self.dash_velocity[0] * 0.9, 
                                 self.dash_velocity[1] * 0.9)
            if abs(self.dash_velocity[0]) < 0.1 and abs(self.dash_velocity[1]) < 0.1:
                self.dash_velocity = (0, 0)
        
        # Apply friction
        self.vx *= self.friction
        self.vy *= self.friction
        
        # Limit speed
        speed = math.sqrt(self.vx * self.vx + self.vy * self.vy)
        if speed > self.max_speed:
            self.vx = (self.vx / speed) * self.max_speed
            self.vy = (self.vy / speed) * self.max_speed
        
        # Calculate new position
        new_x = self.x + self.vx
        new_y = self.y + self.vy
        
        # Check arena boundaries
        if arena_rect.left + self.radius <= new_x <= arena_rect.right - self.radius:
            if arena_rect.top + self.radius <= new_y <= arena_rect.bottom - self.radius:
                # Check obstacle collision
                can_move_x = True
                can_move_y = True
                
                player_rect = pygame.Rect(new_x - self.radius, self.y - self.radius,
                                         self.radius * 2, self.radius * 2)
                for obstacle in obstacles:
                    if player_rect.colliderect(obstacle.rect):
                        can_move_x = False
                        
                player_rect = pygame.Rect(self.x - self.radius, new_y - self.radius,
                                         self.radius * 2, self.radius * 2)
                for obstacle in obstacles:
                    if player_rect.colliderect(obstacle.rect):
                        can_move_y = False
                
                # Check collision with other player
                if other_player:
                    dist = math.sqrt((new_x - other_player.x)**2 + 
                                   (new_y - other_player.y)**2)
                    if dist < self.radius + other_player.radius:
                        # Push away from other player
                        push_angle = math.atan2(new_y - other_player.y, 
                                               new_x - other_player.x)
                        self.vx = math.cos(push_angle) * 3
                        self.vy = math.sin(push_angle) * 3
                        can_move_x = False
                        can_move_y = False
                
                if can_move_x:
                    self.x = new_x
                else:
                    self.vx *= -0.5
                    
                if can_move_y:
                    self.y = new_y
                else:
                    self.vy *= -0.5
            else:
                self.vy *= -0.8
        else:
            self.vx *= -0.8
            
        # Dash
        if keys[self.controls['dash']] and self.dash_cooldown <= 0:
            self.dash_cooldown = 90
            self.dash_active = True
            dash_power = 12
            self.dash_velocity = (math.cos(self.facing_angle) * dash_power,
                                 math.sin(self.facing_angle) * dash_power)
            # Create dash effect
            for _ in range(20):
                angle = self.facing_angle + random.uniform(-0.5, 0.5)
                speed = random.uniform(2, 6)
                vx = math.cos(angle) * speed
                vy = math.sin(angle) * speed
                self.particles.append(Particle(self.x, self.y, self.light_color, 
                                              (vx, vy), 30))
                                              
        # Check dash collision with other player (push mechanic)
        if self.dash_active and other_player and other_player.health > 0:
            dist = math.sqrt((self.x - other_player.x)**2 + 
                           (self.y - other_player.y)**2)
            if dist < self.radius + other_player.radius + 10:  # Slightly larger collision for dash
                # Push the other player
                push_angle = math.atan2(other_player.y - self.y, 
                                       other_player.x - self.x)
                push_power = 15
                other_player.vx = math.cos(push_angle) * push_power
                other_player.vy = math.sin(push_angle) * push_power
                
                # Create impact effect
                for _ in range(15):
                    angle = push_angle + random.uniform(-1, 1)
                    speed = random.uniform(3, 8)
                    vx = math.cos(angle) * speed
                    vy = math.sin(angle) * speed
                    self.particles.append(Particle(other_player.x, other_player.y, 
                                                  WHITE, (vx, vy), 25))
                
                # End dash after collision
                self.dash_active = False
                self.dash_velocity = (0, 0)
                
        # Update cooldowns
        self.dash_cooldown = max(0, self.dash_cooldown - 1)
        self.shoot_cooldown = max(0, self.shoot_cooldown - 1)
        self.invulnerable = max(0, self.invulnerable - 1)
        self.hit_flash = max(0, self.hit_flash - 1)
        
        # Update particles
        self.particles = [p for p in self.particles if p.lifetime > 0]
        for p in self.particles:
            p.update()
            
    def shoot(self):
        if self.shoot_cooldown <= 0:
            self.shoot_cooldown = 25
            # Add spread for variety
            spread = random.uniform(-0.05, 0.05)
            shoot_angle = self.facing_angle + spread
            
            # Spawn arrow slightly in front of player
            spawn_dist = 25
            arrow_x = self.x + math.cos(shoot_angle) * spawn_dist
            arrow_y = self.y + math.sin(shoot_angle) * spawn_dist
            
            # Recoil effect
            self.vx -= math.cos(shoot_angle) * 2
            self.vy -= math.sin(shoot_angle) * 2
            
            return Arrow(arrow_x, arrow_y, shoot_angle, self.color)
        return None
        
    def take_damage(self, source_x=None, source_y=None):
        if self.invulnerable <= 0 and self.health > 0:
            self.health -= 1
            self.invulnerable = 90
            self.hit_flash = 20
            
            # Knockback
            if source_x is not None and source_y is not None:
                knockback_angle = math.atan2(self.y - source_y, self.x - source_x)
                self.vx = math.cos(knockback_angle) * 8
                self.vy = math.sin(knockback_angle) * 8
            
            # Create damage particles
            for _ in range(25):
                angle = random.uniform(0, math.pi * 2)
                speed = random.uniform(2, 8)
                vx = math.cos(angle) * speed
                vy = math.sin(angle) * speed
                color = random.choice([RED, self.color])
                self.particles.append(Particle(self.x, self.y, color, (vx, vy), 40))
                
            return True
        return False
        
    def draw(self, screen, camera_offset):
        ox, oy = camera_offset
        
        # Draw particles
        for p in self.particles:
            p.draw(screen, camera_offset)
        
        # Draw dead player as a ghost/transparent
        if self.health <= 0:
            x = int(self.x + ox)
            y = int(self.y + oy)
            # Draw as a faded circle on the ground
            pygame.draw.circle(screen, (50, 50, 50), (x, y), self.radius + 5, 2)
            pygame.draw.circle(screen, self.dark_color, (x, y), self.radius, 1)
            # Draw X mark
            pygame.draw.line(screen, RED, (x-10, y-10), (x+10, y+10), 3)
            pygame.draw.line(screen, RED, (x-10, y+10), (x+10, y-10), 3)
            return
            
        # Skip drawing if invulnerable flashing
        if self.invulnerable > 0 and self.invulnerable % 8 < 4:
            return
            
        x = int(self.x + ox)
        y = int(self.y + oy)
        
        # Draw shadow
        shadow_size = self.radius + 2
        pygame.draw.ellipse(screen, (0, 0, 0, 128), 
                           (x - shadow_size, y + self.radius//2 - 2, 
                            shadow_size * 2, shadow_size))
        
        # Draw player body
        color = WHITE if self.hit_flash > 0 else self.color
        pygame.draw.circle(screen, self.dark_color, (x, y), self.radius + 2)
        pygame.draw.circle(screen, color, (x, y), self.radius)
        pygame.draw.circle(screen, self.light_color, (x - 3, y - 3), self.radius - 4)
        
        # Draw weapon (bow)
        bow_dist = 20
        bow_x = x + math.cos(self.facing_angle) * bow_dist
        bow_y = y + math.sin(self.facing_angle) * bow_dist
        
        # Bow arc
        bow_angle1 = self.facing_angle + math.pi/3
        bow_angle2 = self.facing_angle - math.pi/3
        bow_end1_x = x + math.cos(bow_angle1) * 25
        bow_end1_y = y + math.sin(bow_angle1) * 25
        bow_end2_x = x + math.cos(bow_angle2) * 25
        bow_end2_y = y + math.sin(bow_angle2) * 25
        
        pygame.draw.line(screen, self.dark_color, 
                        (bow_end1_x, bow_end1_y), (bow_x, bow_y), 3)
        pygame.draw.line(screen, self.dark_color, 
                        (bow_end2_x, bow_end2_y), (bow_x, bow_y), 3)
        pygame.draw.line(screen, WHITE, 
                        (bow_end1_x, bow_end1_y), (bow_end2_x, bow_end2_y), 2)
        
        # Draw cooldown bar
        if self.dash_cooldown > 0:
            bar_width = 40
            bar_height = 4
            bar_x = x - bar_width // 2
            bar_y = y - self.radius - 15
            
            pygame.draw.rect(screen, DARK_GRAY, 
                           (bar_x, bar_y, bar_width, bar_height))
            fill_width = int(bar_width * (1 - self.dash_cooldown / 90))
            pygame.draw.rect(screen, PURPLE, 
                           (bar_x, bar_y, fill_width, bar_height))

class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Archer Arena - Tactical Combat")
        self.clock = pygame.time.Clock()
        self.camera = Camera()
        
        # Fonts
        self.font_huge = pygame.font.Font(None, 96)
        self.font_large = pygame.font.Font(None, 64)
        self.font_medium = pygame.font.Font(None, 42)
        self.font_small = pygame.font.Font(None, 32)
        
        self.reset_game()
        
    def reset_game(self):
        # Define arena
        self.arena_rect = pygame.Rect(ARENA_LEFT, ARENA_TOP, ARENA_SIZE, ARENA_SIZE)
        
        # Player controls
        controls1 = {
            'left': pygame.K_a, 'right': pygame.K_d,
            'up': pygame.K_w, 'down': pygame.K_s,
            'shoot': pygame.K_e, 'dash': pygame.K_q
        }
        controls2 = {
            'left': pygame.K_LEFT, 'right': pygame.K_RIGHT,
            'up': pygame.K_UP, 'down': pygame.K_DOWN,
            'shoot': pygame.K_RSHIFT, 'dash': pygame.K_PERIOD
        }
        
        # Create players
        self.player1 = Player(ARENA_LEFT + 100, ARENA_TOP + ARENA_SIZE // 2,
                             BLUE, "Player 1", controls1)
        self.player2 = Player(ARENA_LEFT + ARENA_SIZE - 100, ARENA_TOP + ARENA_SIZE // 2,
                             RED, "Player 2", controls2)
        
        # Initialize game objects
        self.arrows = []
        self.meteors = []
        self.particles = []
        self.obstacles = self.create_obstacles()
        self.game_over = False
        self.winner = None
        self.round_win_timer = 0
        self.round_number = 1
        
    def create_obstacles(self):
        obstacles = []
        
        # Strategic obstacle placement
        positions = [
            (ARENA_LEFT + ARENA_SIZE // 2 - 40, ARENA_TOP + 150, 80, 40),
            (ARENA_LEFT + ARENA_SIZE // 2 - 40, ARENA_TOP + ARENA_SIZE - 190, 80, 40),
            (ARENA_LEFT + 150, ARENA_TOP + ARENA_SIZE // 2 - 20, 40, 40),
            (ARENA_LEFT + ARENA_SIZE - 190, ARENA_TOP + ARENA_SIZE // 2 - 20, 40, 40),
            (ARENA_LEFT + ARENA_SIZE // 2 - 30, ARENA_TOP + ARENA_SIZE // 2 - 20, 60, 40),
        ]
        
        for x, y, w, h in positions:
            obstacles.append(Obstacle(x, y, w, h))
            
        return obstacles
        
    def check_arrow_collisions(self):
        for arrow in self.arrows[:]:
            # Check player collisions
            dist1 = math.sqrt((arrow.x - self.player1.x)**2 + 
                            (arrow.y - self.player1.y)**2)
            dist2 = math.sqrt((arrow.x - self.player2.x)**2 + 
                            (arrow.y - self.player2.y)**2)
            
            if dist1 < self.player1.radius + 5 and arrow.owner_color != self.player1.color:
                if self.player1.take_damage(arrow.x, arrow.y):
                    self.arrows.remove(arrow)
                    self.camera.add_shake(8)
                    if self.player1.health <= 0:
                        self.player2.score += 1
                        self.round_win_timer = 150
                        
            elif dist2 < self.player2.radius + 5 and arrow.owner_color != self.player2.color:
                if self.player2.take_damage(arrow.x, arrow.y):
                    self.arrows.remove(arrow)
                    self.camera.add_shake(8)
                    if self.player2.health <= 0:
                        self.player1.score += 1
                        self.round_win_timer = 150
                        
            # Check obstacle collisions
            arrow_rect = pygame.Rect(arrow.x - 5, arrow.y - 5, 10, 10)
            for obstacle in self.obstacles:
                if obstacle.rect.colliderect(arrow_rect):
                    obstacle.hit()
                    if arrow in self.arrows:
                        self.arrows.remove(arrow)
                        # Create sparks
                        for _ in range(8):
                            vx = random.uniform(-4, 4)
                            vy = random.uniform(-4, 2)
                            self.particles.append(Particle(arrow.x, arrow.y,
                                                         arrow.owner_color, (vx, vy)))
                    break
                    
            # Remove out of bounds arrows
            if (arrow.x < ARENA_LEFT - 100 or arrow.x > ARENA_LEFT + ARENA_SIZE + 100 or
                arrow.y < ARENA_TOP - 100 or arrow.y > ARENA_TOP + ARENA_SIZE + 100 or
                arrow.lifetime <= 0):
                if arrow in self.arrows:
                    self.arrows.remove(arrow)
                    
    def check_meteor_collisions(self):
        for meteor in self.meteors[:]:
            if meteor.update():
                # Check player hits
                dist1 = math.sqrt((meteor.x - self.player1.x)**2 + 
                                (meteor.y - self.player1.y)**2)
                dist2 = math.sqrt((meteor.x - self.player2.x)**2 + 
                                (meteor.y - self.player2.y)**2)
                
                if dist1 < meteor.impact_radius:
                    self.player1.take_damage(meteor.x, meteor.y)
                    self.camera.add_shake(15)
                    
                if dist2 < meteor.impact_radius:
                    self.player2.take_damage(meteor.x, meteor.y)
                    self.camera.add_shake(15)
                    
                # Create explosion
                for _ in range(50):
                    angle = random.uniform(0, math.pi * 2)
                    speed = random.uniform(2, 12)
                    vx = math.cos(angle) * speed
                    vy = math.sin(angle) * speed - 5
                    color = random.choice([ORANGE, RED, YELLOW])
                    self.particles.append(Particle(meteor.x, meteor.y, color, 
                                                  (vx, vy), 50))
                    
                self.meteors.remove(meteor)
                
    def update_with_keys(self, keys):
        """Update game with given key states (for AI training)"""
        
        # Update camera
        self.camera.update()
        
        # Update players only if they are alive
        if self.player1.health > 0:
            self.player1.update(keys, self.obstacles, self.player2, self.arena_rect)
        if self.player2.health > 0:
            self.player2.update(keys, self.obstacles, self.player1, self.arena_rect)
        
        # Shooting (only if alive)
        if self.player1.health > 0 and keys[self.player1.controls['shoot']]:
            arrow = self.player1.shoot()
            if arrow:
                self.arrows.append(arrow)
                
        if self.player2.health > 0 and keys[self.player2.controls['shoot']]:
            arrow = self.player2.shoot()
            if arrow:
                self.arrows.append(arrow)
                
        # Update arrows
        for arrow in self.arrows:
            arrow.update()
            
        # Update obstacles
        for obstacle in self.obstacles:
            obstacle.update()
            
        # Check for camping (only for alive players)
        if self.player1.health > 0 and self.player1.idle_time > 240:  # 4 seconds
            self.meteors.append(Meteor(self.player1.x, self.player1.y))
            self.player1.idle_time = 0
            
        if self.player2.health > 0 and self.player2.idle_time > 240:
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
        self.round_number += 1
        
        # Reset positions
        self.player1.x = ARENA_LEFT + 100
        self.player1.y = ARENA_TOP + ARENA_SIZE // 2
        self.player2.x = ARENA_LEFT + ARENA_SIZE - 100
        self.player2.y = ARENA_TOP + ARENA_SIZE // 2
        
        # Reset velocities and states
        self.player1.vx = 0
        self.player1.vy = 0
        self.player1.health = 3
        self.player1.idle_time = 0
        self.player1.dash_cooldown = 0
        self.player1.dash_velocity = (0, 0)
        self.player1.invulnerable = 0
        
        self.player2.vx = 0
        self.player2.vy = 0
        self.player2.health = 3
        self.player2.idle_time = 0
        self.player2.dash_cooldown = 0
        self.player2.dash_velocity = (0, 0)
        self.player2.invulnerable = 0
        
        # Clear projectiles
        self.arrows.clear()
        self.meteors.clear()
        self.particles.clear()
        
    def draw_arena(self, screen, camera_offset):
        ox, oy = camera_offset
        
        # Draw arena floor
        arena_rect = pygame.Rect(ARENA_LEFT + ox, ARENA_TOP + oy, 
                                ARENA_SIZE, ARENA_SIZE)
        pygame.draw.rect(screen, GROUND_COLOR, arena_rect)
        
        # Draw grid pattern
        grid_size = 50
        for i in range(ARENA_SIZE // grid_size + 1):
            x = ARENA_LEFT + i * grid_size + ox
            pygame.draw.line(screen, (45, 50, 60), 
                           (x, ARENA_TOP + oy), 
                           (x, ARENA_TOP + ARENA_SIZE + oy), 1)
            
        for i in range(ARENA_SIZE // grid_size + 1):
            y = ARENA_TOP + i * grid_size + oy
            pygame.draw.line(screen, (45, 50, 60), 
                           (ARENA_LEFT + ox, y), 
                           (ARENA_LEFT + ARENA_SIZE + ox, y), 1)
        
        # Draw arena border
        pygame.draw.rect(screen, BORDER_COLOR, arena_rect, 5)
        
        # Draw corner decorations
        corner_size = 20
        corners = [
            (ARENA_LEFT + ox, ARENA_TOP + oy),
            (ARENA_LEFT + ARENA_SIZE + ox - corner_size, ARENA_TOP + oy),
            (ARENA_LEFT + ox, ARENA_TOP + ARENA_SIZE + oy - corner_size),
            (ARENA_LEFT + ARENA_SIZE + ox - corner_size, 
             ARENA_TOP + ARENA_SIZE + oy - corner_size)
        ]
        
        for cx, cy in corners:
            pygame.draw.rect(screen, BORDER_COLOR, 
                           (cx, cy, corner_size, corner_size))
            
    def draw_ui(self, screen):
        # Title
        title = self.font_large.render("ARCHER ARENA", True, WHITE)
        title_rect = title.get_rect(center=(SCREEN_WIDTH // 2, 35))
        screen.blit(title, title_rect)
        
        # Round indicator
        round_text = self.font_small.render(f"Raunt {self.round_number}", 
                                           True, YELLOW)
        round_rect = round_text.get_rect(center=(SCREEN_WIDTH // 2, 70))
        screen.blit(round_text, round_rect)
        
        # Player 1 Stats
        p1_x = 50
        p1_y = 100
        
        # Name and score
        name_text = self.font_medium.render(f"{self.player1.name}: {self.player1.score}", 
                                           True, self.player1.color)
        screen.blit(name_text, (p1_x, p1_y))
        
        # Health hearts
        for i in range(self.player1.max_health):
            heart_x = p1_x + i * 35
            heart_y = p1_y + 50
            color = RED if i < self.player1.health else DARK_GRAY
            # Draw heart shape
            pygame.draw.circle(screen, color, (heart_x, heart_y), 12)
            pygame.draw.circle(screen, color, (heart_x + 14, heart_y), 12)
            pygame.draw.polygon(screen, color, 
                              [(heart_x - 12, heart_y + 5),
                               (heart_x + 26, heart_y + 5),
                               (heart_x + 7, heart_y + 25)])
        
        # Player 2 Stats
        p2_x = SCREEN_WIDTH - 250
        p2_y = 100
        
        # Name and score
        name_text = self.font_medium.render(f"{self.player2.name}: {self.player2.score}", 
                                           True, self.player2.color)
        screen.blit(name_text, (p2_x, p2_y))
        
        # Health hearts
        for i in range(self.player2.max_health):
            heart_x = p2_x + i * 35
            heart_y = p2_y + 50
            color = RED if i < self.player2.health else DARK_GRAY
            pygame.draw.circle(screen, color, (heart_x, heart_y), 12)
            pygame.draw.circle(screen, color, (heart_x + 14, heart_y), 12)
            pygame.draw.polygon(screen, color, 
                              [(heart_x - 12, heart_y + 5),
                               (heart_x + 26, heart_y + 5),
                               (heart_x + 7, heart_y + 25)])
        
        # Controls help
        controls_y = SCREEN_HEIGHT - 50
        
        p1_controls = self.font_small.render("P1: WASD Move | E Shoot | Q Dash", 
                                            True, WHITE)
        screen.blit(p1_controls, (50, controls_y))
        
        p2_controls = self.font_small.render("P2: Arrow Keys Move | RShift Shoot | . Dash", 
                                            True, WHITE)
        p2_rect = p2_controls.get_rect(right=SCREEN_WIDTH - 50, y=controls_y)
        screen.blit(p2_controls, p2_rect)
        
    def draw(self):
        # Background
        self.screen.fill(BLACK)
        
        # Get camera offset
        camera_offset = self.camera.get_offset()
        
        # Draw arena
        self.draw_arena(self.screen, camera_offset)
        
        # Draw obstacles
        for obstacle in self.obstacles:
            obstacle.draw(self.screen, camera_offset)
            
        # Draw particles (bottom layer)
        for p in self.particles:
            p.draw(self.screen, camera_offset)
            
        # Draw arrows
        for arrow in self.arrows:
            arrow.draw(self.screen, camera_offset)
            
        # Draw meteors
        for meteor in self.meteors:
            meteor.draw(self.screen, camera_offset)
            
        # Draw players
        self.player1.draw(self.screen, camera_offset)
        self.player2.draw(self.screen, camera_offset)
        
        # Draw UI (no camera shake)
        self.draw_ui(self.screen)
        
        # Draw round win message
        if self.round_win_timer > 60:
            # Create overlay
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
            overlay.set_alpha(128)
            overlay.fill(BLACK)
            self.screen.blit(overlay, (0, 0))
            
            # Winner text
            winner_name = "Player 1" if self.player2.health <= 0 else "Player 2"
            winner_color = self.player1.color if self.player2.health <= 0 else self.player2.color
            
            text = self.font_huge.render(f"{winner_name} Kazandı!", 
                                        True, winner_color)
            text_rect = text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 50))
            
            # Draw text with shadow
            shadow_rect = text_rect.copy()
            shadow_rect.x += 4
            shadow_rect.y += 4
            shadow_text = self.font_huge.render(f"{winner_name} Kazandı!", 
                                               True, BLACK)
            self.screen.blit(shadow_text, shadow_rect)
            self.screen.blit(text, text_rect)
            
            # Show current score
            score_text = self.font_large.render(f"Skor: {self.player1.score} - {self.player2.score}", 
                                               True, WHITE)
            score_rect = score_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 30))
            self.screen.blit(score_text, score_rect)
            
    def draw_game_over(self):
        # Dark overlay
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        overlay.set_alpha(180)
        overlay.fill(BLACK)
        self.screen.blit(overlay, (0, 0))
        
        # Victory text
        victory_text = self.font_huge.render(f"{self.winner.name} Oyunu Kazandı!", 
                                            True, self.winner.color)
        victory_rect = victory_text.get_rect(center=(SCREEN_WIDTH // 2, 
                                                    SCREEN_HEIGHT // 2 - 100))
        self.screen.blit(victory_text, victory_rect)
        
        # Final score
        score_text = self.font_large.render(f"Final Skor: {self.player1.score} - {self.player2.score}", 
                                           True, WHITE)
        score_rect = score_text.get_rect(center=(SCREEN_WIDTH // 2, 
                                                SCREEN_HEIGHT // 2))
        self.screen.blit(score_text, score_rect)
        
        # Play again prompt
        prompt_text = self.font_medium.render("SPACE - Tekrar Oyna | ESC - Çıkış", 
                                             True, YELLOW)
        prompt_rect = prompt_text.get_rect(center=(SCREEN_WIDTH // 2, 
                                                  SCREEN_HEIGHT // 2 + 100))
        self.screen.blit(prompt_text, prompt_rect)
        
    def update(self):
        """Normal update method that gets keys from pygame"""
        keys = pygame.key.get_pressed()
        self.update_with_keys(keys)
        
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