import pygame
import math
import random
from archer_arena import Game as ArenaGame

pygame.init()

# Constants
SCREEN_WIDTH = 1200
SCREEN_HEIGHT = 800
FPS = 60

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
CYAN = (0, 200, 200)

class Particle:
    def __init__(self, x, y, vx, vy, color, size=3, lifetime=60):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.color = color
        self.size = size
        self.lifetime = lifetime
        self.max_lifetime = lifetime
        
    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += 0.2  # Gravity
        self.lifetime -= 1
        
    def draw(self, screen):
        if self.lifetime > 0:
            alpha = self.lifetime / self.max_lifetime
            current_size = int(self.size * alpha)
            if current_size > 0:
                pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), current_size)

class FloatingArrow:
    def __init__(self):
        self.reset()
        
    def reset(self):
        # Random starting position from edges
        edge = random.choice(['left', 'right', 'top', 'bottom'])
        if edge == 'left':
            self.x = -50
            self.y = random.randint(100, SCREEN_HEIGHT - 100)
            self.vx = random.uniform(2, 4)
            self.vy = random.uniform(-1, 1)
        elif edge == 'right':
            self.x = SCREEN_WIDTH + 50
            self.y = random.randint(100, SCREEN_HEIGHT - 100)
            self.vx = random.uniform(-4, -2)
            self.vy = random.uniform(-1, 1)
        elif edge == 'top':
            self.x = random.randint(100, SCREEN_WIDTH - 100)
            self.y = -50
            self.vx = random.uniform(-1, 1)
            self.vy = random.uniform(2, 4)
        else:  # bottom
            self.x = random.randint(100, SCREEN_WIDTH - 100)
            self.y = SCREEN_HEIGHT + 50
            self.vx = random.uniform(-1, 1)
            self.vy = random.uniform(-4, -2)
            
        self.angle = math.atan2(self.vy, self.vx)
        self.color = random.choice([BLUE, RED, YELLOW, CYAN])
        self.trail = []
        
    def update(self):
        self.x += self.vx
        self.y += self.vy
        
        # Add to trail
        self.trail.append((self.x, self.y))
        if len(self.trail) > 20:
            self.trail.pop(0)
            
        # Reset if off screen
        if (self.x < -100 or self.x > SCREEN_WIDTH + 100 or 
            self.y < -100 or self.y > SCREEN_HEIGHT + 100):
            self.reset()
            
    def draw(self, screen):
        # Draw trail
        for i, (tx, ty) in enumerate(self.trail):
            alpha = i / len(self.trail)
            size = int(2 * alpha)
            if size > 0:
                color = tuple(int(c * alpha * 0.5) for c in self.color)
                pygame.draw.circle(screen, color, (int(tx), int(ty)), size)
        
        # Draw arrow
        arrow_length = 30
        end_x = self.x - math.cos(self.angle) * arrow_length
        end_y = self.y - math.sin(self.angle) * arrow_length
        
        pygame.draw.line(screen, self.color, 
                        (self.x, self.y), (end_x, end_y), 3)
        
        # Draw arrowhead
        head_angle1 = self.angle + 2.5
        head_angle2 = self.angle - 2.5
        head_length = 12
        
        head1_x = self.x + math.cos(head_angle1) * head_length
        head1_y = self.y + math.sin(head_angle1) * head_length
        head2_x = self.x + math.cos(head_angle2) * head_length
        head2_y = self.y + math.sin(head_angle2) * head_length
        
        pygame.draw.polygon(screen, self.color, 
                          [(self.x, self.y), (head1_x, head1_y), (head2_x, head2_y)])

class Button:
    def __init__(self, x, y, width, height, text, color, hover_color, text_color=WHITE):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.color = color
        self.hover_color = hover_color
        self.text_color = text_color
        self.is_hovered = False
        self.font = pygame.font.Font(None, 48)
        self.click_particles = []
        
    def update(self, mouse_pos):
        self.is_hovered = self.rect.collidepoint(mouse_pos)
        # Update particles
        self.click_particles = [p for p in self.click_particles if p.lifetime > 0]
        for p in self.click_particles:
            p.update()
        
    def draw(self, screen):
        # Draw button shadow
        shadow_rect = self.rect.copy()
        shadow_rect.x += 5
        shadow_rect.y += 5
        pygame.draw.rect(screen, BLACK, shadow_rect, border_radius=15)
        
        # Draw button
        color = self.hover_color if self.is_hovered else self.color
        pygame.draw.rect(screen, color, self.rect, border_radius=15)
        
        # Draw border
        border_color = WHITE if self.is_hovered else LIGHT_GRAY
        pygame.draw.rect(screen, border_color, self.rect, 3, border_radius=15)
        
        # Draw text
        text_surface = self.font.render(self.text, True, self.text_color)
        text_rect = text_surface.get_rect(center=self.rect.center)
        screen.blit(text_surface, text_rect)
        
        # Draw particles
        for p in self.click_particles:
            p.draw(screen)
        
    def handle_click(self):
        # Create click effect particles
        for _ in range(20):
            angle = random.uniform(0, math.pi * 2)
            speed = random.uniform(2, 6)
            vx = math.cos(angle) * speed
            vy = math.sin(angle) * speed
            self.click_particles.append(
                Particle(self.rect.centerx, self.rect.centery, vx, vy, 
                        random.choice([WHITE, self.hover_color]), 4, 30)
            )
        return True

class MainMenu:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Archer Arena - Ana Menü")
        self.clock = pygame.time.Clock()
        
        # Fonts
        self.title_font = pygame.font.Font(None, 120)
        self.subtitle_font = pygame.font.Font(None, 36)
        self.text_font = pygame.font.Font(None, 32)
        
        # Menu state
        self.current_menu = "main"  # main, controls, settings
        self.running = True
        self.game_started = False
        
        # Background elements
        self.arrows = [FloatingArrow() for _ in range(8)]
        self.particles = []
        
        # Create buttons
        self.create_buttons()
        
        # Animation variables
        self.title_y_offset = 0
        self.title_animation_time = 0
        
    def create_buttons(self):
        button_width = 300
        button_height = 70
        button_x = SCREEN_WIDTH // 2 - button_width // 2
        start_y = 350
        spacing = 90
        
        self.main_buttons = {
            'start': Button(button_x, start_y, button_width, button_height, 
                          "Oyunu Başlat", BLUE, CYAN),
            'controls': Button(button_x, start_y + spacing, button_width, button_height, 
                             "Kontroller", GREEN, (100, 255, 100)),
            'settings': Button(button_x, start_y + spacing * 2, button_width, button_height, 
                             "Ayarlar", PURPLE, (220, 100, 255)),
            'quit': Button(button_x, start_y + spacing * 3, button_width, button_height, 
                          "Çıkış", RED, (255, 100, 100))
        }
        
        # Back button for sub-menus
        self.back_button = Button(50, SCREEN_HEIGHT - 100, 150, 60, 
                                 "Geri", GRAY, LIGHT_GRAY)
        
    def update(self):
        # Update background elements
        for arrow in self.arrows:
            arrow.update()
            
        # Update particles
        self.particles = [p for p in self.particles if p.lifetime > 0]
        for p in self.particles:
            p.update()
            
        # Title animation
        self.title_animation_time += 0.05
        self.title_y_offset = math.sin(self.title_animation_time) * 10
        
        # Update buttons based on current menu
        mouse_pos = pygame.mouse.get_pos()
        
        if self.current_menu == "main":
            for button in self.main_buttons.values():
                button.update(mouse_pos)
        else:
            self.back_button.update(mouse_pos)
            
    def handle_event(self, event):
        if event.type == pygame.QUIT:
            self.running = False
            
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                if self.current_menu != "main":
                    self.current_menu = "main"
                else:
                    self.running = False
                    
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:  # Left click
                self.handle_click()
                
    def handle_click(self):
        mouse_pos = pygame.mouse.get_pos()
        
        if self.current_menu == "main":
            if self.main_buttons['start'].rect.collidepoint(mouse_pos):
                self.main_buttons['start'].handle_click()
                self.game_started = True
                self.running = False
                
            elif self.main_buttons['controls'].rect.collidepoint(mouse_pos):
                self.main_buttons['controls'].handle_click()
                self.current_menu = "controls"
                
            elif self.main_buttons['settings'].rect.collidepoint(mouse_pos):
                self.main_buttons['settings'].handle_click()
                self.current_menu = "settings"
                
            elif self.main_buttons['quit'].rect.collidepoint(mouse_pos):
                self.main_buttons['quit'].handle_click()
                pygame.time.wait(300)  # Wait for particle effect
                self.running = False
                
        else:  # In sub-menu
            if self.back_button.rect.collidepoint(mouse_pos):
                self.back_button.handle_click()
                self.current_menu = "main"
                
    def draw_main_menu(self):
        # Draw title with glow effect
        title_text = "ARCHER ARENA"
        
        # Glow effect
        for i in range(3):
            glow_surf = self.title_font.render(title_text, True, (50, 50, 150))
            glow_rect = glow_surf.get_rect(center=(SCREEN_WIDTH // 2, 150 + self.title_y_offset))
            glow_surf.set_alpha(50 - i * 15)
            scale = 1 + i * 0.02
            glow_surf = pygame.transform.scale(glow_surf, 
                                              (int(glow_rect.width * scale), 
                                               int(glow_rect.height * scale)))
            glow_rect = glow_surf.get_rect(center=(SCREEN_WIDTH // 2, 150 + self.title_y_offset))
            self.screen.blit(glow_surf, glow_rect)
        
        # Main title
        title_surf = self.title_font.render(title_text, True, WHITE)
        title_rect = title_surf.get_rect(center=(SCREEN_WIDTH // 2, 150 + self.title_y_offset))
        self.screen.blit(title_surf, title_rect)
        
        # Subtitle
        subtitle = "İki Oyunculu Okçu Düellosu"
        subtitle_surf = self.subtitle_font.render(subtitle, True, YELLOW)
        subtitle_rect = subtitle_surf.get_rect(center=(SCREEN_WIDTH // 2, 230))
        self.screen.blit(subtitle_surf, subtitle_rect)
        
        # Draw buttons
        for button in self.main_buttons.values():
            button.draw(self.screen)
            
    def draw_controls_menu(self):
        # Title
        title = self.title_font.render("KONTROLLER", True, WHITE)
        title_rect = title.get_rect(center=(SCREEN_WIDTH // 2, 100))
        self.screen.blit(title, title_rect)
        
        # Player 1 Controls
        p1_y = 250
        p1_title = self.subtitle_font.render("Player 1 (Mavi)", True, BLUE)
        self.screen.blit(p1_title, (200, p1_y))
        
        p1_controls = [
            "W A S D - Hareket",
            "E - Ateş Et",
            "Q - Dash"
        ]
        
        for i, control in enumerate(p1_controls):
            text = self.text_font.render(control, True, WHITE)
            self.screen.blit(text, (200, p1_y + 50 + i * 35))
            
        # Player 2 Controls
        p2_y = 250
        p2_title = self.subtitle_font.render("Player 2 (Kırmızı)", True, RED)
        self.screen.blit(p2_title, (700, p2_y))
        
        p2_controls = [
            "Ok Tuşları - Hareket",
            "Sağ Shift - Ateş Et",
            ". (Nokta) - Dash"
        ]
        
        for i, control in enumerate(p2_controls):
            text = self.text_font.render(control, True, WHITE)
            self.screen.blit(text, (700, p2_y + 50 + i * 35))
            
        # Game Rules
        rules_y = 450
        rules_title = self.subtitle_font.render("Oyun Kuralları", True, YELLOW)
        rules_rect = rules_title.get_rect(center=(SCREEN_WIDTH // 2, rules_y))
        self.screen.blit(rules_title, rules_rect)
        
        rules = [
            "• Her oyuncunun 3 canı vardır",
            "• İlk 5 puana ulaşan oyunu kazanır",
            "• 4 saniye hareketsiz kalırsanız meteor düşer",
            "• Engelleri taktiksel olarak kullanın"
        ]
        
        for i, rule in enumerate(rules):
            text = self.text_font.render(rule, True, WHITE)
            text_rect = text.get_rect(center=(SCREEN_WIDTH // 2, rules_y + 50 + i * 35))
            self.screen.blit(text, text_rect)
            
        # Back button
        self.back_button.draw(self.screen)
        
    def draw_settings_menu(self):
        # Title
        title = self.title_font.render("AYARLAR", True, WHITE)
        title_rect = title.get_rect(center=(SCREEN_WIDTH // 2, 100))
        self.screen.blit(title, title_rect)
        
        # Settings info
        settings_y = 300
        settings_text = [
            "Ses: Açık (Yakında)",
            "Zorluk: Normal (Yakında)",
            "Tam Ekran: Kapalı (Yakında)"
        ]
        
        for i, text in enumerate(settings_text):
            surf = self.subtitle_font.render(text, True, LIGHT_GRAY)
            rect = surf.get_rect(center=(SCREEN_WIDTH // 2, settings_y + i * 60))
            self.screen.blit(surf, rect)
            
        # Coming soon message
        soon_text = "Ayarlar yakında eklenecek!"
        soon_surf = self.text_font.render(soon_text, True, YELLOW)
        soon_rect = soon_surf.get_rect(center=(SCREEN_WIDTH // 2, 500))
        self.screen.blit(soon_surf, soon_rect)
        
        # Back button
        self.back_button.draw(self.screen)
        
    def draw(self):
        # Background gradient
        for y in range(SCREEN_HEIGHT):
            color_value = int(20 + (y / SCREEN_HEIGHT) * 30)
            color = (color_value, color_value, color_value + 10)
            pygame.draw.line(self.screen, color, (0, y), (SCREEN_WIDTH, y))
            
        # Draw floating arrows
        for arrow in self.arrows:
            arrow.draw(self.screen)
            
        # Draw particles
        for p in self.particles:
            p.draw(self.screen)
            
        # Draw current menu
        if self.current_menu == "main":
            self.draw_main_menu()
        elif self.current_menu == "controls":
            self.draw_controls_menu()
        elif self.current_menu == "settings":
            self.draw_settings_menu()
            
    def run(self):
        while self.running:
            for event in pygame.event.get():
                self.handle_event(event)
                
            self.update()
            self.draw()
            
            pygame.display.flip()
            self.clock.tick(FPS)
            
        return self.game_started

def main():
    while True:
        # Show main menu
        menu = MainMenu()
        should_start_game = menu.run()
        
        if should_start_game:
            # Start the game
            game = ArenaGame()
            game.run()
        else:
            # User quit from menu
            break
            
    pygame.quit()

if __name__ == "__main__":
    main()