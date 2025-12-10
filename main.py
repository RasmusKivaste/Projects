"""
Buckshot Roulette - A tense game of chance and strategy
Inspired by the popular indie game
"""

import pygame
import random
import math
import sys
from enum import Enum

# Initialize Pygame
pygame.init()

# Constants
SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
FPS = 60

# Colors - Dark, atmospheric palette inspired by Buckshot Roulette
BLACK = (5, 5, 5)
DARK_BLACK = (15, 15, 20)
WHITE = (240, 240, 240)
OFF_WHITE = (200, 200, 200)
RED = (180, 30, 30)
BRIGHT_RED = (255, 50, 50)
DARK_RED = (100, 10, 10)
GREEN = (40, 180, 40)
BRIGHT_GREEN = (60, 255, 60)
DARK_GREEN = (20, 100, 20)
GRAY = (80, 80, 80)
DARK_GRAY = (40, 40, 40)
LIGHT_GRAY = (120, 120, 120)
GOLD = (255, 200, 50)
DARK_GOLD = (180, 140, 30)
BROWN = (60, 40, 25)
DARK_BROWN = (40, 25, 15)
METAL_GRAY = (70, 70, 75)
YELLOW = (255, 220, 100)
ORANGE = (255, 140, 50)
CRIMSON = (150, 20, 20)
# Atmospheric colors
SMOKE = (30, 30, 35)
AMBIENT = (25, 25, 30)

# Game states
class GameState(Enum):
    MENU = 1
    PLAYING = 2
    GAME_OVER = 3
    ITEM_SELECT = 4

class Chamber:
    def __init__(self, is_live=True):
        self.is_live = is_live  # True = live round, False = blank
        self.revealed = False
    
    def reveal(self):
        self.revealed = True

class Item:
    def __init__(self, name, description, effect):
        self.name = name
        self.description = description
        self.effect = effect  # Function to call when used
        self.used = False

class Player:
    def __init__(self, name, is_ai=False):
        self.name = name
        self.health = 3
        self.max_health = 3
        self.is_ai = is_ai
        self.items = []
        self.handcuffed = False
        self.handcuff_turns = 0
        self.saw_active = False
        self.adrenaline_active = False
    
    def take_damage(self, amount=1):
        self.health = max(0, self.health - amount)
        return self.health <= 0
    
    def heal(self, amount=1):
        self.health = min(self.max_health, self.health + amount)
    
    def add_item(self, item):
        self.items.append(item)
    
    def use_item(self, item_index, target=None):
        if 0 <= item_index < len(self.items):
            item = self.items[item_index]
            if not item.used:
                result = item.effect(self, target)
                item.used = True
                return result
        return None

class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Buckshot Roulette")
        self.clock = pygame.time.Clock()
        self.state = GameState.MENU
        
        # Fonts
        self.font_large = pygame.font.Font(None, 72)
        self.font_medium = pygame.font.Font(None, 48)
        self.font_small = pygame.font.Font(None, 32)
        self.font_tiny = pygame.font.Font(None, 24)
        
        # Game variables
        self.player = None
        self.opponent = None
        self.chambers = []
        self.current_chamber = 0
        self.current_turn = "player"  # "player" or "opponent"
        self.round = 1
        self.selected_item = None
        self.animation_timer = 0
        self.shake_offset = (0, 0)
        self.last_action = ""
        
        # Initialize items
        self.init_items()
    
    def init_items(self):
        """Initialize available items"""
        # Create wrapper functions that have access to self
        def make_handcuffs(game):
            def use(user, target):
                if target:
                    target.handcuffed = True
                    target.handcuff_turns = 1
                    return f"{user.name} handcuffed {target.name}!"
                return None
            return use
        
        def make_magnifying_glass(game):
            def use(user, target):
                if game.current_chamber < len(game.chambers):
                    game.chambers[game.current_chamber].reveal()
                    is_live = game.chambers[game.current_chamber].is_live
                    return f"Next chamber: {'LIVE' if is_live else 'BLANK'}"
                return None
            return use
        
        def make_cigarette(game):
            def use(user, target):
                user.heal(1)
                return f"{user.name} restored 1 health!"
            return use
        
        def make_saw(game):
            def use(user, target):
                user.saw_active = True
                return f"{user.name} activated saw - next shot deals double damage!"
            return use
        
        def make_beer(game):
            def use(user, target):
                if game.current_chamber < len(game.chambers):
                    game.chambers.pop(game.current_chamber)
                    if game.current_chamber >= len(game.chambers):
                        game.current_chamber = 0
                    return f"{user.name} removed a chamber!"
                return None
            return use
        
        def make_adrenaline(game):
            def use(user, target):
                user.adrenaline_active = True
                return f"{user.name} activated adrenaline!"
            return use
        
        self.available_items = [
            Item("Handcuffs", "Skip opponent's next turn", make_handcuffs(self)),
            Item("Magnifying Glass", "Reveal next chamber", make_magnifying_glass(self)),
            Item("Cigarette", "Restore 1 health", make_cigarette(self)),
            Item("Saw", "Double damage next shot", make_saw(self)),
            Item("Beer", "Remove current chamber", make_beer(self)),
            Item("Adrenaline", "Skip your turn if blank", make_adrenaline(self)),
        ]
    
    def reset_game(self):
        """Reset game to initial state"""
        self.player = Player("You", False)
        self.opponent = Player("Dealer", True)
        self.round = 1
        self.current_turn = "player"
        self.selected_item = None
        self.animation_timer = 0
        self.shake_offset = (0, 0)
        self.last_action = ""
        
        # Give starting items
        self.give_starting_items()
        
        # Load revolver
        self.load_revolver()
    
    def give_starting_items(self):
        """Give starting items to players"""
        # Player gets 2 random items
        player_items = random.sample(self.available_items, min(2, len(self.available_items)))
        for item_template in player_items:
            new_item = Item(item_template.name, item_template.description, item_template.effect)
            self.player.items.append(new_item)
        
        # Opponent gets 2 random items
        opponent_items = random.sample(self.available_items, min(2, len(self.available_items)))
        for item_template in opponent_items:
            new_item = Item(item_template.name, item_template.description, item_template.effect)
            self.opponent.items.append(new_item)
    
    def load_revolver(self):
        """Load the revolver with random chambers"""
        self.chambers = []
        num_chambers = 6
        
        # Determine number of live rounds (1-3)
        num_live = random.randint(1, 3)
        num_blanks = num_chambers - num_live
        
        # Create chambers
        chambers = [Chamber(True) for _ in range(num_live)]
        chambers.extend([Chamber(False) for _ in range(num_blanks)])
        
        # Shuffle
        random.shuffle(chambers)
        self.chambers = chambers
        self.current_chamber = 0
    
    
    def shoot(self, shooter, target):
        """Fire the revolver"""
        if self.current_chamber >= len(self.chambers):
            # Reload if empty
            self.load_revolver()
            return "Revolver reloaded!"
        
        chamber = self.chambers[self.current_chamber]
        is_live = chamber.is_live
        chamber.revealed = True
        
        # Check for saw (double damage)
        damage = 1
        if hasattr(shooter, 'saw_active') and shooter.saw_active:
            damage = 2
            shooter.saw_active = False
        
        # Apply damage
        if is_live:
            target.take_damage(damage)
            self.shake_screen()
            result = f"{shooter.name} shot {target.name} with a LIVE round! (-{damage} HP)"
        else:
            result = f"{shooter.name} shot {target.name} with a BLANK! No damage."
        
        # Check adrenaline (skip turn if blank)
        if not is_live and hasattr(shooter, 'adrenaline_active') and shooter.adrenaline_active:
            shooter.adrenaline_active = False
            result += " Adrenaline activated - turn skipped!"
            return result
        
        # Move to next chamber
        self.current_chamber += 1
        
        # Switch turns
        if is_live:
            self.current_turn = "opponent" if self.current_turn == "player" else "player"
        
        return result
    
    def shake_screen(self):
        """Create screen shake effect"""
        self.shake_offset = (random.randint(-10, 10), random.randint(-10, 10))
        self.animation_timer = 0.2
    
    def ai_turn(self):
        """Handle AI opponent's turn"""
        # Simple AI strategy
        if self.opponent.handcuffed:
            self.opponent.handcuff_turns -= 1
            if self.opponent.handcuff_turns <= 0:
                self.opponent.handcuffed = False
            self.last_action = "Dealer is handcuffed - turn skipped!"
            self.current_turn = "player"
            return
        
        # Use items if health is low
        if self.opponent.health <= 1:
            for i, item in enumerate(self.opponent.items):
                if not item.used and item.name == "Cigarette":
                    self.use_item(self.opponent, i)
                    return
        
        # Use magnifying glass if available
        for i, item in enumerate(self.opponent.items):
            if not item.used and item.name == "Magnifying Glass":
                self.use_item(self.opponent, i)
                return
        
        # Otherwise, just shoot
        self.last_action = self.shoot(self.opponent, self.player)
        if self.player.health <= 0:
            self.state = GameState.GAME_OVER
    
    def use_item(self, user, item_index):
        """Use an item"""
        target = self.opponent if user == self.player else self.player
        result = user.use_item(item_index, target)
        if result:
            self.last_action = result
    
    def update(self, dt):
        """Update game state"""
        if self.state == GameState.PLAYING:
            # Update animation timer
            if self.animation_timer > 0:
                self.animation_timer -= dt
                if self.animation_timer <= 0:
                    self.shake_offset = (0, 0)
            
            # Handle AI turn
            if self.current_turn == "opponent" and self.opponent:
                self.ai_turn()
            
            # Check game over conditions
            if self.player.health <= 0:
                self.state = GameState.GAME_OVER
            elif self.opponent.health <= 0:
                self.state = GameState.GAME_OVER
    
    def draw_revolver(self, screen, x, y, width, height):
        """Draw a clear, understandable revolver"""
        # Background glow for visibility
        bg_glow = pygame.Surface((width + 100, height + 100), pygame.SRCALPHA)
        pygame.draw.ellipse(bg_glow, (*SMOKE, 100), (50, 50, width, height))
        screen.blit(bg_glow, (x - 50, y - 50))
        
        # Shadow/glow effect
        shadow_surf = pygame.Surface((width + 60, height + 60), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow_surf, (*BLACK, 150), (30, height + 10, width, 40))
        screen.blit(shadow_surf, (x - 30, y - 30))
        
        # Revolver grip (wooden, clear and visible)
        grip_width = width // 3
        grip_height = height // 2
        grip_x = x
        grip_y = y + height//2
        
        # Grip shadow
        grip_shadow = [
            (grip_x + 3, grip_y + 3),
            (grip_x + grip_width//2 + 3, grip_y + grip_height + 3),
            (grip_x + grip_width + 3, grip_y + grip_height - 5 + 3),
            (grip_x + grip_width + 3, grip_y + 10 + 3),
        ]
        pygame.draw.polygon(screen, BLACK, grip_shadow)
        
        # Grip main (clear brown wood)
        grip_points = [
            (grip_x, grip_y),
            (grip_x + grip_width//2, grip_y + grip_height),
            (grip_x + grip_width, grip_y + grip_height - 5),
            (grip_x + grip_width, grip_y + 10),
        ]
        pygame.draw.polygon(screen, DARK_BROWN, grip_points)
        pygame.draw.polygon(screen, BROWN, grip_points, 3)
        # Grip texture lines (wood grain) - clearer
        for i in range(5):
            line_y = grip_y + 15 + i * 20
            if line_y < grip_y + grip_height - 5:
                pygame.draw.line(screen, BROWN, (grip_x + 8, line_y), (grip_x + grip_width - 8, line_y), 2)
        
        # Main body (metal, clear)
        body_rect = pygame.Rect(x + grip_width, y + height//4, width - grip_width - width//3, height//2)
        # Metal with clear borders
        pygame.draw.rect(screen, METAL_GRAY, body_rect)
        pygame.draw.rect(screen, DARK_GRAY, body_rect, 4)
        # Highlight
        highlight_rect = pygame.Rect(body_rect.x, body_rect.y, body_rect.width, 8)
        pygame.draw.rect(screen, LIGHT_GRAY, highlight_rect)
        
        # Barrel (clear and visible)
        barrel_width = width // 3
        barrel_height = height // 3
        barrel_x = x + width - barrel_width - 30
        barrel_y = y + height//2 - barrel_height//2
        
        # Barrel shadow
        pygame.draw.rect(screen, BLACK, (barrel_x + 4, barrel_y + 4, barrel_width, barrel_height))
        # Barrel main
        pygame.draw.rect(screen, DARK_GRAY, (barrel_x, barrel_y, barrel_width, barrel_height))
        pygame.draw.rect(screen, METAL_GRAY, (barrel_x, barrel_y, barrel_width, barrel_height), 3)
        # Barrel highlight
        pygame.draw.rect(screen, LIGHT_GRAY, (barrel_x, barrel_y, barrel_width, 5))
        # Barrel tip
        muzzle_rect = pygame.Rect(barrel_x + barrel_width - 20, barrel_y, 20, barrel_height)
        pygame.draw.rect(screen, BLACK, muzzle_rect)
        pygame.draw.rect(screen, METAL_GRAY, muzzle_rect, 3)
        # Muzzle opening (clear)
        pygame.draw.circle(screen, BLACK, (barrel_x + barrel_width - 10, barrel_y + barrel_height//2), barrel_height//3)
        pygame.draw.circle(screen, DARK_GRAY, (barrel_x + barrel_width - 10, barrel_y + barrel_height//2), barrel_height//3, 2)
        
        # Cylinder (LARGE and CLEAR - the most important part!)
        cylinder_radius = min(width, height) // 3  # Bigger!
        cylinder_x = x + width // 2 - 30
        cylinder_y = y + height // 2
        
        # Cylinder shadow (clear)
        pygame.draw.circle(screen, BLACK, (cylinder_x + 5, cylinder_y + 5), cylinder_radius + 5)
        # Cylinder main (clear metal)
        pygame.draw.circle(screen, DARK_GRAY, (cylinder_x, cylinder_y), cylinder_radius)
        pygame.draw.circle(screen, METAL_GRAY, (cylinder_x, cylinder_y), cylinder_radius, 5)
        # Inner rim
        pygame.draw.circle(screen, LIGHT_GRAY, (cylinder_x, cylinder_y), cylinder_radius - 3, 2)
        # Cylinder center
        pygame.draw.circle(screen, BLACK, (cylinder_x, cylinder_y), cylinder_radius // 2)
        pygame.draw.circle(screen, METAL_GRAY, (cylinder_x, cylinder_y), cylinder_radius // 2, 2)
        
        # Draw chambers (MUCH CLEARER - bigger and more visible)
        for i in range(6):
            angle = (i * 2 * math.pi / 6) - math.pi / 2
            chamber_x = cylinder_x + int(math.cos(angle) * cylinder_radius * 0.75)
            chamber_y = cylinder_y + int(math.sin(angle) * cylinder_radius * 0.75)
            
            # Current chamber highlight (VERY visible)
            if i == self.current_chamber % len(self.chambers):
                # Big glow
                for glow_size in [20, 18, 15, 12, 10]:
                    alpha = 220 - glow_size * 8
                    glow_surf = pygame.Surface((glow_size * 2, glow_size * 2), pygame.SRCALPHA)
                    pygame.draw.circle(glow_surf, (*ORANGE, alpha), (glow_size, glow_size), glow_size)
                    screen.blit(glow_surf, (chamber_x - glow_size, chamber_y - glow_size))
                # Arrow pointing to current chamber
                arrow_size = 15
                arrow_points = [
                    (chamber_x, chamber_y - arrow_size - 5),
                    (chamber_x - arrow_size//2, chamber_y - 5),
                    (chamber_x + arrow_size//2, chamber_y - 5)
                ]
                pygame.draw.polygon(screen, YELLOW, arrow_points)
            
            # Chamber hole (BIGGER and CLEARER)
            if i < len(self.chambers):
                chamber = self.chambers[i]
                chamber_size = 12  # Bigger!
                
                if chamber.revealed:
                    # Revealed - VERY clear
                    if chamber.is_live:
                        # Live round - BRIGHT RED, very clear
                        pygame.draw.circle(screen, BRIGHT_RED, (chamber_x, chamber_y), chamber_size)
                        pygame.draw.circle(screen, RED, (chamber_x, chamber_y), chamber_size - 2)
                        pygame.draw.circle(screen, CRIMSON, (chamber_x, chamber_y), chamber_size - 4)
                        # Brass base
                        pygame.draw.circle(screen, GOLD, (chamber_x, chamber_y + 4), chamber_size - 3)
                        # Label
                        label = self.font_tiny.render("LIVE", True, WHITE)
                        label_rect = label.get_rect(center=(chamber_x, chamber_y - chamber_size - 8))
                        screen.blit(label, label_rect)
                    else:
                        # Blank - BRIGHT GREEN, very clear
                        pygame.draw.circle(screen, BRIGHT_GREEN, (chamber_x, chamber_y), chamber_size)
                        pygame.draw.circle(screen, GREEN, (chamber_x, chamber_y), chamber_size - 2)
                        pygame.draw.circle(screen, DARK_GREEN, (chamber_x, chamber_y), chamber_size - 4)
                        # Brass base
                        pygame.draw.circle(screen, GOLD, (chamber_x, chamber_y + 4), chamber_size - 3)
                        # Label
                        label = self.font_tiny.render("BLANK", True, WHITE)
                        label_rect = label.get_rect(center=(chamber_x, chamber_y - chamber_size - 8))
                        screen.blit(label, label_rect)
                else:
                    # Unknown - dark but visible
                    pygame.draw.circle(screen, BLACK, (chamber_x, chamber_y), chamber_size)
                    pygame.draw.circle(screen, DARK_GRAY, (chamber_x, chamber_y), chamber_size - 2)
                    pygame.draw.circle(screen, GRAY, (chamber_x, chamber_y), chamber_size - 2, 2)
                    # Question mark
                    q_text = self.font_tiny.render("?", True, LIGHT_GRAY)
                    q_rect = q_text.get_rect(center=(chamber_x, chamber_y))
                    screen.blit(q_text, q_rect)
            else:
                # Empty chamber
                pygame.draw.circle(screen, DARK_GRAY, (chamber_x, chamber_y), chamber_size - 2)
                pygame.draw.circle(screen, GRAY, (chamber_x, chamber_y), chamber_size - 2, 2)
        
        # Hammer (clear and visible)
        hammer_x = cylinder_x - cylinder_radius - 20
        hammer_y = cylinder_y - 25
        # Hammer shadow
        pygame.draw.circle(screen, BLACK, (hammer_x + 3, hammer_y + 3), 12)
        # Hammer main
        pygame.draw.circle(screen, METAL_GRAY, (hammer_x, hammer_y), 12)
        pygame.draw.circle(screen, DARK_GRAY, (hammer_x, hammer_y), 12, 4)
        # Hammer highlight
        pygame.draw.circle(screen, LIGHT_GRAY, (hammer_x - 4, hammer_y - 4), 5)
        
        # Label above revolver
        revolver_label = self.font_medium.render("REVOLVER", True, WHITE)
        label_rect = revolver_label.get_rect(center=(x + width//2, y - 30))
        # Shadow
        shadow_label = self.font_medium.render("REVOLVER", True, BLACK)
        screen.blit(shadow_label, (label_rect.x + 2, label_rect.y + 2))
        screen.blit(revolver_label, label_rect)
    
    def draw_character(self, screen, x, y, char_type, health, is_active):
        """Draw dealer character (behind revolver)"""
        char_width = 250
        char_height = 350
        
        # Glow effect if active turn
        if is_active:
            glow_surf = pygame.Surface((char_width + 60, char_height + 60), pygame.SRCALPHA)
            glow_color = BRIGHT_RED
            for radius in range(40, 0, -5):
                alpha = max(0, 60 - radius)
                pygame.draw.ellipse(glow_surf, (*glow_color, alpha), 
                                  (30 - radius//2, char_height + 10 - radius//2, 
                                   char_width + radius, 50 + radius))
            screen.blit(glow_surf, (x - 30, y - 30))
        
        # Character shadow (behind)
        shadow_surf = pygame.Surface((char_width, char_height), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow_surf, (*BLACK, 180), (0, char_height - 25, char_width, 40))
        screen.blit(shadow_surf, (x, y))
        
        # Dealer - suit, formal, CLEAR
        # Head
        head_radius = 50
        head_x = x + char_width // 2
        head_y = y + 60
        pygame.draw.circle(screen, DARK_GRAY, (head_x, head_y), head_radius)
        pygame.draw.circle(screen, GRAY, (head_x, head_y), head_radius, 3)
        
        # Hat (dealer style - clear)
        hat_rect = pygame.Rect(head_x - 40, head_y - head_radius - 20, 80, 25)
        pygame.draw.rect(screen, BLACK, hat_rect)
        pygame.draw.rect(screen, DARK_GRAY, hat_rect, 3)
        hat_brim = pygame.Rect(head_x - 60, head_y - head_radius + 8, 120, 10)
        pygame.draw.ellipse(screen, BLACK, hat_brim)
        pygame.draw.ellipse(screen, DARK_GRAY, hat_brim, 2)
        
        # Eyes (clear and visible)
        eye_y = head_y + 8
        pygame.draw.circle(screen, WHITE, (head_x - 15, eye_y), 8)
        pygame.draw.circle(screen, WHITE, (head_x + 15, eye_y), 8)
        pygame.draw.circle(screen, BLACK, (head_x - 15, eye_y), 6)
        pygame.draw.circle(screen, BLACK, (head_x + 15, eye_y), 6)
        # Eye shine
        pygame.draw.circle(screen, WHITE, (head_x - 13, eye_y - 2), 2)
        pygame.draw.circle(screen, WHITE, (head_x + 17, eye_y - 2), 2)
        
        # Body (suit - clear)
        body_rect = pygame.Rect(x + char_width//2 - 50, y + 110, 100, 180)
        pygame.draw.rect(screen, DARK_GRAY, body_rect)
        pygame.draw.rect(screen, BLACK, body_rect, 4)
        # Suit details
        pygame.draw.line(screen, BLACK, (head_x, y + 110), (head_x, y + 200), 3)
        # Tie (red, clear)
        tie_rect = pygame.Rect(head_x - 6, y + 120, 12, 50)
        pygame.draw.rect(screen, RED, tie_rect)
        pygame.draw.rect(screen, DARK_RED, tie_rect, 2)
        
        # Arms (clear)
        arm_left = pygame.Rect(x + char_width//2 - 60, y + 130, 18, 90)
        pygame.draw.rect(screen, DARK_GRAY, arm_left)
        pygame.draw.rect(screen, BLACK, arm_left, 2)
        arm_right = pygame.Rect(x + char_width//2 + 42, y + 130, 18, 90)
        pygame.draw.rect(screen, DARK_GRAY, arm_right)
        pygame.draw.rect(screen, BLACK, arm_right, 2)
        
        # Hands (clear)
        pygame.draw.circle(screen, GRAY, (x + char_width//2 - 51, y + 220), 10)
        pygame.draw.circle(screen, GRAY, (x + char_width//2 + 51, y + 220), 10)
        pygame.draw.circle(screen, DARK_GRAY, (x + char_width//2 - 51, y + 220), 10, 2)
        pygame.draw.circle(screen, DARK_GRAY, (x + char_width//2 + 51, y + 220), 10, 2)
        
        # Legs (clear)
        leg_left = pygame.Rect(x + char_width//2 - 35, y + 290, 30, 60)
        pygame.draw.rect(screen, BLACK, leg_left)
        pygame.draw.rect(screen, DARK_GRAY, leg_left, 2)
        leg_right = pygame.Rect(x + char_width//2 + 5, y + 290, 30, 60)
        pygame.draw.rect(screen, BLACK, leg_right)
        pygame.draw.rect(screen, DARK_GRAY, leg_right, 2)
        
        # Name label (clear)
        name_text = self.font_medium.render("DEALER", True, WHITE)
        name_rect = name_text.get_rect(center=(head_x, y - 30))
        # Shadow
        shadow_text = self.font_medium.render("DEALER", True, BLACK)
        screen.blit(shadow_text, (name_rect.x + 2, name_rect.y + 2))
        screen.blit(name_text, name_rect)
    
    def draw_health_bar(self, screen, x, y, width, height, health, max_health, name):
        """Draw realistic health bar"""
        # Outer border (dark)
        pygame.draw.rect(screen, BLACK, (x - 2, y - 2, width + 4, height + 4))
        
        # Background (dark red)
        pygame.draw.rect(screen, DARK_RED, (x, y, width, height))
        
        # Health fill (with gradient effect)
        health_width = int(width * (health / max_health))
        if health_width > 0:
            # Main health color
            pygame.draw.rect(screen, RED, (x, y, health_width, height))
            # Highlight on top
            if health_width > 5:
                pygame.draw.rect(screen, BRIGHT_RED, (x, y, health_width, height // 3))
            # Low health warning (pulsing effect)
            if health <= 1 and int(pygame.time.get_ticks() / 200) % 2:
                pygame.draw.rect(screen, CRIMSON, (x, y, health_width, height))
        
        # Border (metallic)
        pygame.draw.rect(screen, METAL_GRAY, (x, y, width, height), 2)
        # Inner highlight
        pygame.draw.line(screen, LIGHT_GRAY, (x + 1, y + 1), (x + width - 2, y + 1), 1)
        
        # Name and health text (with shadow)
        name_text = self.font_small.render(f"{name}", True, BLACK)
        screen.blit(name_text, (x + 3, y - 23))
        name_text = self.font_small.render(f"{name}", True, WHITE)
        screen.blit(name_text, (x + 2, y - 24))
        
        health_text = self.font_medium.render(f"{health}/{max_health}", True, BLACK)
        health_rect = health_text.get_rect(center=(x + width//2, y + height//2 + 1))
        screen.blit(health_text, health_rect)
        health_text = self.font_medium.render(f"{health}/{max_health}", True, OFF_WHITE)
        health_rect = health_text.get_rect(center=(x + width//2, y + height//2))
        screen.blit(health_text, health_rect)
    
    def draw_item_button(self, screen, x, y, width, height, item, index, selected=False):
        """Draw a realistic item button"""
        # Shadow
        shadow_rect = pygame.Rect(x + 3, y + 3, width, height)
        pygame.draw.rect(screen, BLACK, shadow_rect)
        
        # Background color based on state
        if item.used:
            bg_color = DARK_GRAY
            border_color = GRAY
        elif selected:
            bg_color = DARK_GOLD
            border_color = GOLD
        else:
            bg_color = SMOKE
            border_color = LIGHT_GRAY
        
        # Main button
        pygame.draw.rect(screen, bg_color, (x, y, width, height))
        
        # Border (with highlight)
        pygame.draw.rect(screen, border_color, (x, y, width, height), 2)
        if not item.used:
            pygame.draw.line(screen, OFF_WHITE, (x + 1, y + 1), (x + width - 2, y + 1), 1)
        
        # Item icon area (left side)
        icon_rect = pygame.Rect(x + 5, y + 5, 30, 30)
        pygame.draw.rect(screen, DARK_GRAY, icon_rect)
        pygame.draw.rect(screen, border_color, icon_rect, 1)
        
        # Item name (bold, with shadow)
        name_text = self.font_tiny.render(item.name.upper(), True, BLACK)
        screen.blit(name_text, (x + 42, y + 8))
        name_text = self.font_tiny.render(item.name.upper(), True, WHITE if not item.used else GRAY)
        screen.blit(name_text, (x + 41, y + 7))
        
        # Description (smaller, gray)
        desc_lines = item.description[:35].split(' ')
        desc_y = y + 25
        line = ""
        for word in desc_lines:
            test_line = line + word + " "
            if len(test_line) <= 30:
                line = test_line
            else:
                if line:
                    desc_text = self.font_tiny.render(line, True, LIGHT_GRAY if not item.used else GRAY)
                    screen.blit(desc_text, (x + 42, desc_y))
                    desc_y += 15
                line = word + " "
        if line:
            desc_text = self.font_tiny.render(line, True, LIGHT_GRAY if not item.used else GRAY)
            screen.blit(desc_text, (x + 42, desc_y))
        
        # Used indicator
        if item.used:
            # Cross out effect
            pygame.draw.line(screen, RED, (x + 5, y + 5), (x + width - 5, y + height - 5), 2)
            used_text = self.font_tiny.render("USED", True, CRIMSON)
            used_rect = used_text.get_rect(center=(x + width//2, y + height//2))
            screen.blit(used_text, used_rect)
    
    def draw_background(self, screen):
        """Draw atmospheric background"""
        # Base dark background
        screen.fill(AMBIENT)
        
        # Vignette effect (darker edges)
        vignette_surf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        center_x, center_y = SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2
        max_dist = math.sqrt(center_x**2 + center_y**2)
        
        for y in range(0, SCREEN_HEIGHT, 20):
            for x in range(0, SCREEN_WIDTH, 20):
                dist = math.sqrt((x - center_x)**2 + (y - center_y)**2)
                alpha = int(100 * (dist / max_dist))
                pygame.draw.circle(vignette_surf, (*BLACK, alpha), (x, y), 10)
        
        screen.blit(vignette_surf, (0, 0))
        
        # Subtle grid pattern (very dark)
        for x in range(0, SCREEN_WIDTH, 80):
            pygame.draw.line(screen, (*BLACK, 30), (x, 0), (x, SCREEN_HEIGHT), 1)
        for y in range(0, SCREEN_HEIGHT, 80):
            pygame.draw.line(screen, (*BLACK, 30), (0, y), (SCREEN_WIDTH, y), 1)
        
        # Ambient light from center
        light_surf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        center = (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
        for radius in range(200, 0, -20):
            alpha = max(0, 20 - radius // 10)
            pygame.draw.circle(light_surf, (*SMOKE, alpha), center, radius)
        screen.blit(light_surf, (0, 0))
    
    def draw(self):
        """Draw everything"""
        # Apply shake offset
        screen_offset_x, screen_offset_y = self.shake_offset
        
        # Draw background
        self.draw_background(self.screen)
        
        if self.state == GameState.MENU:
            # Title with glow effect
            title_text = "BUCKSHOT ROULETTE"
            # Glow layers
            for offset in [(2, 2), (1, 1)]:
                title = self.font_large.render(title_text, True, DARK_RED)
                title_rect = title.get_rect(center=(SCREEN_WIDTH//2 + offset[0], SCREEN_HEIGHT//2 - 100 + offset[1]))
                self.screen.blit(title, title_rect)
            # Main title
            title = self.font_large.render(title_text, True, BRIGHT_RED)
            title_rect = title.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 - 100))
            self.screen.blit(title, title_rect)
            
            # Subtitle
            subtitle = self.font_small.render("A GAME OF CHANCE AND STRATEGY", True, GRAY)
            subtitle_rect = subtitle.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 - 40))
            self.screen.blit(subtitle, subtitle_rect)
            
            # Start button (glowing)
            button_y = SCREEN_HEIGHT//2 + 40
            button_glow = int(math.sin(pygame.time.get_ticks() / 500) * 10 + 20)
            button_rect = pygame.Rect(SCREEN_WIDTH//2 - 150, button_y - 25, 300, 60)
            # Glow effect
            glow_surf = pygame.Surface((320, 80), pygame.SRCALPHA)
            pygame.draw.rect(glow_surf, (*RED, button_glow), (10, 10, 300, 60), border_radius=5)
            self.screen.blit(glow_surf, (SCREEN_WIDTH//2 - 160, button_y - 35))
            # Button
            pygame.draw.rect(self.screen, DARK_RED, button_rect, border_radius=5)
            pygame.draw.rect(self.screen, RED, button_rect, 3, border_radius=5)
            text = self.font_medium.render("PRESS SPACE TO START", True, WHITE)
            text_rect = text.get_rect(center=button_rect.center)
            self.screen.blit(text, text_rect)
            
            # Instructions (smaller, at bottom)
            instructions = [
                "Shoot yourself or your opponent • Live rounds deal damage",
                "Blanks are safe • Use items strategically",
                "Last one standing wins"
            ]
            for i, line in enumerate(instructions):
                text = self.font_tiny.render(line, True, LIGHT_GRAY)
                text_rect = text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT - 100 + i * 25))
                self.screen.blit(text, text_rect)
        
        elif self.state == GameState.PLAYING:
            # Draw revolver (centered, larger and clearer)
            revolver_width = 500
            revolver_height = 300
            revolver_x = SCREEN_WIDTH // 2 - revolver_width // 2 + screen_offset_x
            revolver_y = SCREEN_HEIGHT // 2 - revolver_height // 2 + screen_offset_y
            
            # Draw dealer character (behind revolver, slightly to the left)
            dealer_x = SCREEN_WIDTH // 2 - 200
            dealer_y = SCREEN_HEIGHT - 350
            self.draw_character(self.screen, dealer_x, dealer_y, "dealer", 
                              self.opponent.health, self.current_turn == "opponent")
            
            # Draw revolver on top of dealer
            self.draw_revolver(self.screen, revolver_x, revolver_y, revolver_width, revolver_height)
            
            # Draw health bars
            self.draw_health_bar(self.screen, 50, 50, 300, 30, 
                                self.player.health, self.player.max_health, self.player.name)
            self.draw_health_bar(self.screen, SCREEN_WIDTH - 350, 50, 300, 30,
                                self.opponent.health, self.opponent.max_health, self.opponent.name)
            
            # Draw current turn indicator (with glow)
            turn_text_str = f"{'YOUR TURN' if self.current_turn == 'player' else 'DEALER TURN'}"
            turn_color = YELLOW if self.current_turn == 'player' else BRIGHT_RED
            # Glow
            for offset in [(2, 2), (1, 1)]:
                turn_text = self.font_medium.render(turn_text_str, True, BLACK)
                turn_rect = turn_text.get_rect(center=(SCREEN_WIDTH//2 + offset[0], 100 + offset[1]))
                self.screen.blit(turn_text, turn_rect)
            # Main text
            turn_text = self.font_medium.render(turn_text_str, True, turn_color)
            turn_rect = turn_text.get_rect(center=(SCREEN_WIDTH//2, 100))
            self.screen.blit(turn_text, turn_rect)
            
            # Draw last action (with background)
            if self.last_action:
                # Background box
                action_bg = pygame.Rect(SCREEN_WIDTH//2 - 300, 130, 600, 40)
                bg_surf = pygame.Surface((600, 40), pygame.SRCALPHA)
                pygame.draw.rect(bg_surf, (*SMOKE, 200), (0, 0, 600, 40))
                self.screen.blit(bg_surf, (SCREEN_WIDTH//2 - 300, 130))
                pygame.draw.rect(self.screen, LIGHT_GRAY, action_bg, 2)
                
                # Text with shadow
                action_text = self.font_small.render(self.last_action, True, BLACK)
                action_rect = action_text.get_rect(center=(SCREEN_WIDTH//2 + 1, 151))
                self.screen.blit(action_text, action_rect)
                action_text = self.font_small.render(self.last_action, True, OFF_WHITE)
                action_rect = action_text.get_rect(center=(SCREEN_WIDTH//2, 150))
                self.screen.blit(action_text, action_rect)
            
            # Draw player items
            item_width = 200
            item_height = 60
            item_spacing = 10
            start_x = 50
            start_y = SCREEN_HEIGHT - 150
            
            for i, item in enumerate(self.player.items):
                x = start_x + i * (item_width + item_spacing)
                selected = (self.selected_item == i)
                self.draw_item_button(self.screen, x, start_y, item_width, item_height, item, i, selected)
            
            # Draw action buttons (only on player's turn)
            if self.current_turn == "player":
                # Shoot self button
                shoot_self_rect = pygame.Rect(SCREEN_WIDTH//2 - 220, SCREEN_HEIGHT - 110, 200, 60)
                # Shadow
                shadow_rect = pygame.Rect(shoot_self_rect.x + 3, shoot_self_rect.y + 3, 200, 60)
                pygame.draw.rect(self.screen, BLACK, shadow_rect, border_radius=5)
                # Button
                pygame.draw.rect(self.screen, DARK_RED, shoot_self_rect, border_radius=5)
                pygame.draw.rect(self.screen, RED, shoot_self_rect, 3, border_radius=5)
                shoot_self_text = self.font_medium.render("SHOOT SELF", True, WHITE)
                text_rect = shoot_self_text.get_rect(center=shoot_self_rect.center)
                self.screen.blit(shoot_self_text, text_rect)
                
                # Shoot opponent button
                shoot_opp_rect = pygame.Rect(SCREEN_WIDTH//2 + 20, SCREEN_HEIGHT - 110, 200, 60)
                # Shadow
                shadow_rect = pygame.Rect(shoot_opp_rect.x + 3, shoot_opp_rect.y + 3, 200, 60)
                pygame.draw.rect(self.screen, BLACK, shadow_rect, border_radius=5)
                # Button
                pygame.draw.rect(self.screen, DARK_RED, shoot_opp_rect, border_radius=5)
                pygame.draw.rect(self.screen, RED, shoot_opp_rect, 3, border_radius=5)
                shoot_opp_text = self.font_medium.render("SHOOT DEALER", True, WHITE)
                text_rect = shoot_opp_text.get_rect(center=shoot_opp_rect.center)
                self.screen.blit(shoot_opp_text, text_rect)
                
                # Use item button (if item selected)
                if self.selected_item is not None:
                    use_item_rect = pygame.Rect(SCREEN_WIDTH//2 - 120, SCREEN_HEIGHT - 45, 240, 35)
                    # Glow effect
                    glow_surf = pygame.Surface((260, 55), pygame.SRCALPHA)
                    pygame.draw.rect(glow_surf, (*GOLD, 100), (10, 10, 240, 35), border_radius=5)
                    self.screen.blit(glow_surf, (SCREEN_WIDTH//2 - 130, SCREEN_HEIGHT - 50))
                    # Button
                    pygame.draw.rect(self.screen, DARK_GOLD, use_item_rect, border_radius=5)
                    pygame.draw.rect(self.screen, GOLD, use_item_rect, 2, border_radius=5)
                    use_text = self.font_small.render("USE SELECTED ITEM", True, BLACK)
                    text_rect = use_text.get_rect(center=use_item_rect.center)
                    self.screen.blit(use_text, text_rect)
        
        elif self.state == GameState.GAME_OVER:
            # Game over screen with dramatic effect
            winner = "YOU WIN!" if self.opponent.health <= 0 else "YOU LOSE!"
            color = BRIGHT_GREEN if self.opponent.health <= 0 else BRIGHT_RED
            dark_color = DARK_GREEN if self.opponent.health <= 0 else DARK_RED
            
            # Glow effect
            for offset in [(3, 3), (2, 2), (1, 1)]:
                text = self.font_large.render(winner, True, dark_color)
                text_rect = text.get_rect(center=(SCREEN_WIDTH//2 + offset[0], SCREEN_HEIGHT//2 - 50 + offset[1]))
                self.screen.blit(text, text_rect)
            
            # Main text
            text = self.font_large.render(winner, True, color)
            text_rect = text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 - 50))
            self.screen.blit(text, text_rect)
            
            # Final score
            score_text = self.font_medium.render(f"Final Health: {self.player.health} vs {self.opponent.health}", True, GRAY)
            score_rect = score_text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 + 20))
            self.screen.blit(score_text, score_rect)
            
            # Restart button
            restart_y = SCREEN_HEIGHT//2 + 80
            restart_rect = pygame.Rect(SCREEN_WIDTH//2 - 150, restart_y - 20, 300, 50)
            pygame.draw.rect(self.screen, DARK_GRAY, restart_rect, border_radius=5)
            pygame.draw.rect(self.screen, LIGHT_GRAY, restart_rect, 2, border_radius=5)
            restart_text = self.font_medium.render("PRESS SPACE TO RESTART", True, WHITE)
            restart_text_rect = restart_text.get_rect(center=restart_rect.center)
            self.screen.blit(restart_text, restart_text_rect)
        
        pygame.display.flip()
    
    def handle_click(self, pos):
        """Handle mouse clicks"""
        if self.state == GameState.PLAYING and self.current_turn == "player":
            x, y = pos
            
            # Check item selection
            item_width = 200
            item_height = 60
            item_spacing = 10
            start_x = 50
            start_y = SCREEN_HEIGHT - 150
            
            for i, item in enumerate(self.player.items):
                item_x = start_x + i * (item_width + item_spacing)
                item_rect = pygame.Rect(item_x, start_y, item_width, item_height)
                if item_rect.collidepoint(x, y) and not item.used:
                    self.selected_item = i if self.selected_item != i else None
                    return
            
            # Check shoot self button
            shoot_self_rect = pygame.Rect(SCREEN_WIDTH//2 - 200, SCREEN_HEIGHT - 100, 180, 50)
            if shoot_self_rect.collidepoint(x, y):
                self.last_action = self.shoot(self.player, self.player)
                if self.player.health <= 0:
                    self.state = GameState.GAME_OVER
                return
            
            # Check shoot opponent button
            shoot_opp_rect = pygame.Rect(SCREEN_WIDTH//2 + 20, SCREEN_HEIGHT - 100, 180, 50)
            if shoot_opp_rect.collidepoint(x, y):
                self.last_action = self.shoot(self.player, self.opponent)
                if self.opponent.health <= 0:
                    self.state = GameState.GAME_OVER
                return
            
            # Check use item button
            if self.selected_item is not None:
                use_item_rect = pygame.Rect(SCREEN_WIDTH//2 - 100, SCREEN_HEIGHT - 40, 200, 30)
                if use_item_rect.collidepoint(x, y):
                    self.use_item(self.player, self.selected_item)
                    self.selected_item = None
                    return
    
    def run(self):
        """Main game loop"""
        running = True
        while running:
            dt = self.clock.tick(FPS) / 1000.0
            
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_SPACE:
                        if self.state == GameState.MENU:
                            self.reset_game()
                            self.state = GameState.PLAYING
                        elif self.state == GameState.GAME_OVER:
                            self.reset_game()
                            self.state = GameState.PLAYING
                    elif event.key == pygame.K_ESCAPE:
                        if self.state == GameState.PLAYING:
                            self.state = GameState.MENU
                        else:
                            running = False
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    if event.button == 1:  # Left click
                        self.handle_click(event.pos)
            
            self.update(dt)
            self.draw()
        
        pygame.quit()
        sys.exit()

if __name__ == "__main__":
    game = Game()
    game.run()
