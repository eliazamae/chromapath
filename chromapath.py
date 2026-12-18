"""
Chromapath - A path-finding puzzle game built with Pygame.

The player must navigate from the top-left corner to the bottom-right corner
of a grid, avoiding red obstacle tiles. The path taken is painted blue.
"""

from typing import List, Tuple, Set, Optional, Dict
import pygame
import sys
import random
import os
import math
import io
import time
import requests
from pygame import mixer
from enum import Enum

# Initialize Pygame
pygame.init()

# ============================================================================
# GAME CONSTANTS
# ============================================================================

# Level Settings
MAX_LEVEL: int = 12
BASE_GRID_SIZE: int = 8
BASE_CELL_SIZE: int = 55  # Base cell size for reference
FIXED_WINDOW_WIDTH: int = 600  # Fixed window width (reduced for smaller screens)
FIXED_WINDOW_HEIGHT: int = 600  # Fixed grid area height (reduced for smaller screens)
UI_HEIGHT: int = 160  # Increased to fit time/move limits
GRID_GROWTH_PER_LEVEL: int = 2

# Time and Move Limits (Competitive Settings)
# Tighter time: early levels ~45s, dropping to a hard minimum of 15s
BASE_TIME_LIMIT_SECONDS: int = 45
TIME_LIMIT_DECREASE_PER_LEVEL: int = 5
MIN_TIME_LIMIT_SECONDS: int = 15
# Move limits are now calculated based on grid size (grid_size * 5) for better scaling
MOVE_LIMIT_MULTIPLIER: float = 4.5  # Fewer moves allowed

# Timing Constants (in frames at 60 FPS)
FPS: int = 60
MESSAGE_DISPLAY_FRAMES: int = 60  # 1 second
VICTORY_EFFECT_FRAMES: int = 60  # 1 second

# Obstacle Generation
BASE_OBSTACLE_PERCENTAGE: float = 0.65
OBSTACLE_INCREASE_PER_LEVEL: float = 0.18
MIN_OBSTACLES_MULTIPLIER: int = 8
OBSTACLE_MIDDLE_CHANCE: float = 0.6
OBSTACLE_MIDDLE_RADIUS: int = 1
OBSTACLE_REDUCTION_ON_RETRY: float = 0.95
MAX_PATH_RETRIES: int = 8
PATTERN_TYPES: List[str] = ['noise', 'cellular', 'spiral', 'radial', 'wave']

# Pokémon theming
POKEMON_TYPES: Dict[str, Tuple[int, int, int]] = {
    "fire": (255, 120, 80),
    "water": (90, 170, 255),
    "grass": (120, 200, 90),
    "electric": (255, 215, 90)
}
TYPE_LIST: List[str] = list(POKEMON_TYPES.keys())
ENCOUNTER_CHANCE: float = 0.4  # Higher chance when near obstacles
ENCOUNTER_TIME_PENALTY: float = 3.5
ENCOUNTER_SCORE_BONUS: int = 25
ENCOUNTER_POPUP_FRAMES: int = 90
COLLECTIBLE_PER_ROWS: int = 5  # 1 collectible per N rows
COLLECTIBLE_SCORE_BONUS: int = 80
COLLECTIBLE_TIME_BONUS: float = 1.5

POKEAPI_ENDPOINT: str = "https://pokeapi.co/api/v2/pokemon/ditto"
POKEAPI_BASE: str = "https://pokeapi.co/api/v2/pokemon/"
PLAYER_POKEMON: str = "pikachu"
# Keep URL for fallback, but network calls use very short timeout to avoid stalls
ASH_SPRITE_URL: str = "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/trainers/ash.png"
FLAG_EMOJI: str = "🏁"
# Local Ash sprite candidates (ordered fallback) - prefer Unova
ASH_SPRITE_CANDIDATES: List[Tuple[str, ...]] = [
    ("Ash Sprites By Alan_Flygon", "Ash Sprites By Alan_Flygon", "Ash (Unova)", "Front (32x64).png"),
    ("Ash Sprites By Alan_Flygon", "Ash Sprites By Alan_Flygon", "Ash (Unova)", "Sprite (16x32).png"),
    ("Ash Sprites By Alan_Flygon", "Ash Sprites By Alan_Flygon", "Ash (Kanto AND Jhoto)", "Front (32x64).png"),
    ("Ash Sprites By Alan_Flygon", "Ash Sprites By Alan_Flygon", "Ash (Kanto AND Jhoto)", "Sprite (16x32).png"),
    ("Ash Sprites By Alan_Flygon", "Ash Sprites By Alan_Flygon", "Ash (Kalos)", "Front (32x64).png"),
    ("Ash Sprites By Alan_Flygon", "Ash Sprites By Alan_Flygon", "Ash (Sinnoh)", "Front (32x64).png"),
    ("Ash Sprites By Alan_Flygon", "Ash Sprites By Alan_Flygon", "Ash (Hoenn)", "Front (32x64).png"),
    ("Ash Sprites By Alan_Flygon", "Ash Sprites By Alan_Flygon", "Ash (Alola)", "Front (32x64).png"),
]
POKEMON_POOL: List[str] = [
    "charmander", "squirtle", "bulbasaur", "eevee", "pidgey",
    "zubat", "geodude", "onix", "psyduck", "jigglypuff",
    "meowth", "abra"
]
TYPE_POKEMON_SPRITES: Dict[str, str] = {
    "fire": "charmander",
    "water": "squirtle",
    "grass": "bulbasaur",
    "electric": "pikachu"
}

# Scoring
BASE_SCORE_MULTIPLIER: int = 1500
MOVE_PENALTY_MULTIPLIER: int = 8
MIN_SCORE: int = 100
OPTIMAL_MOVES_MULTIPLIER: float = 1.5
SPEED_BONUS_MULTIPLIER: float = 1.2

# Particle System
PARTICLE_MIN_SIZE: int = 2
PARTICLE_MAX_SIZE: int = 5
PARTICLE_MIN_SPEED: float = 1.0
PARTICLE_MAX_SPEED: float = 3.0
PARTICLE_MIN_LIFE: int = 20
PARTICLE_MAX_LIFE: int = 40
PARTICLE_SIZE_DECAY: float = 0.1
MOVEMENT_PARTICLES: int = 3
VICTORY_PARTICLES: int = 30
VICTORY_PARTICLE_SPAWN_CHANCE: float = 0.3
VICTORY_PARTICLE_MIN_COUNT: int = 1
VICTORY_PARTICLE_MAX_COUNT: int = 3

# Visual Effects
PULSE_SPEED_PLAYER: float = 0.01
PULSE_AMPLITUDE_PLAYER: int = 5
PULSE_SPEED_GOAL: float = 0.005
PULSE_AMPLITUDE_GOAL: int = 3
GLOW_INFLATE: int = 10
GLOW_ALPHA_VICTORY: int = 100
GLOW_ALPHA_GOAL: int = 50
HIGHLIGHT_INFLATE: int = -4
BORDER_RADIUS: int = 3
BORDER_RADIUS_SMALL: int = 2
BORDER_RADIUS_GLOW: int = 5
GRID_ANIMATION_CHANCE: float = 0.1
COLOR_SHIFT_RANGE: int = 5

# Sound Settings
SOUND_VOLUME: float = 0.5
MUSIC_VOLUME: float = 0.15
# Enable network sprite fetching (Ash/Pokémon/goal) with short timeouts
POKEMON_FETCH_ENABLED: bool = True
MUSIC_LOOP: int = -1  # Loop indefinitely
SOUNDS_DIR: str = 'sounds'
BEST_SCORE_FILE: str = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'best_score.txt')

# UI Settings
FONT_SIZE_LARGE: int = 18  # Larger for important messages
FONT_SIZE_MEDIUM: int = 15  # For stats labels
FONT_SIZE_SMALL: int = 12  # For instructions
FONT_NAME: str = 'Arial'
UI_PADDING: int = 10
UI_LINE_HEIGHT: int = 22  # Adjusted spacing
UI_TEXT_OFFSET_X: int = 20
UI_TEXT_OFFSET_Y: int = 12
UI_INSTRUCTIONS_OFFSET_X: int = 260
MESSAGE_CENTER_Y_OFFSET: int = 25  # Higher up for visibility
RESTART_HINT_Y_OFFSET: int = 55
ICON_SIZE: int = 32

# Colors
WHITE: Tuple[int, int, int] = (255, 255, 255)
BLACK: Tuple[int, int, int] = (30, 30, 30)
RED: Tuple[int, int, int] = (255, 100, 100)
GREEN: Tuple[int, int, int] = (100, 255, 100)
BLUE: Tuple[int, int, int] = (100, 100, 255)
GRAY: Tuple[int, int, int] = (200, 200, 200)
YELLOW: Tuple[int, int, int] = (255, 255, 100)
PURPLE: Tuple[int, int, int] = (200, 100, 255)
GOLD: Tuple[int, int, int] = (255, 215, 0)

# Enhanced color palette for UI
UI_BG: Tuple[int, int, int] = (245, 247, 250)  # Light gray-blue background
UI_CARD_BG: Tuple[int, int, int] = (255, 255, 255)  # White cards
UI_BORDER: Tuple[int, int, int] = (220, 225, 230)  # Light border
UI_TEXT_PRIMARY: Tuple[int, int, int] = (40, 44, 52)  # Dark text
UI_TEXT_SECONDARY: Tuple[int, int, int] = (120, 125, 135)  # Gray text
UI_ACCENT_BLUE: Tuple[int, int, int] = (70, 130, 255)  # Bright blue
UI_ACCENT_GREEN: Tuple[int, int, int] = (76, 175, 80)  # Material green
UI_ACCENT_RED: Tuple[int, int, int] = (244, 67, 54)  # Material red
UI_ACCENT_ORANGE: Tuple[int, int, int] = (255, 152, 0)  # Material orange
UI_SHADOW: Tuple[int, int, int] = (0, 0, 0)  # For shadows

PARTICLE_COLORS: List[Tuple[int, int, int]] = [
    (255, 255, 255),
    (255, 255, 200),
    (255, 240, 150)
]
PLAYER_HIGHLIGHT: Tuple[int, int, int] = (255, 255, 200)
GOAL_HIGHLIGHT: Tuple[int, int, int] = (255, 150, 255)

# Movement Directions
DIRECTIONS: List[Tuple[int, int]] = [(0, 1), (1, 0), (0, -1), (-1, 0)]

# ============================================================================
# PERSISTENT HIGH SCORE
# ============================================================================

def load_best_score() -> int:
    """Load the saved best score from disk, or 0 if missing/invalid."""
    try:
        with open(BEST_SCORE_FILE, 'r', encoding='utf-8') as score_file:
            return max(0, int(score_file.read().strip()))
    except (OSError, ValueError):
        return 0


def save_best_score(score: int) -> None:
    """Persist the best score so it survives app restarts."""
    try:
        with open(BEST_SCORE_FILE, 'w', encoding='utf-8') as score_file:
            score_file.write(str(max(0, int(score))))
    except OSError:
        pass


# ============================================================================
# COLOR THEORY & PROCEDURAL ART FUNCTIONS
# ============================================================================

class ColorScheme(Enum):
    """Color scheme types based on color theory."""
    COMPLEMENTARY = "complementary"
    ANALOGOUS = "analogous"
    TRIADIC = "triadic"
    MONOCHROMATIC = "monochromatic"


def hsv_to_rgb(h: float, s: float, v: float) -> Tuple[int, int, int]:
    """Convert HSV to RGB color."""
    if s == 0:
        return (int(v * 255), int(v * 255), int(v * 255))
    
    h = h / 60.0
    i = int(h)
    f = h - i
    p = v * (1 - s)
    q = v * (1 - s * f)
    t = v * (1 - s * (1 - f))
    
    if i == 0:
        r, g, b = v, t, p
    elif i == 1:
        r, g, b = q, v, p
    elif i == 2:
        r, g, b = p, v, t
    elif i == 3:
        r, g, b = p, q, v
    elif i == 4:
        r, g, b = t, p, v
    else:
        r, g, b = v, p, q
    
    return (int(r * 255), int(g * 255), int(b * 255))


def generate_color_scheme(level: int, scheme_type: ColorScheme) -> Dict[str, Tuple[int, int, int]]:
    """
    Generate a color scheme based on color theory principles.
    
    Args:
        level: Current game level (affects hue rotation)
        scheme_type: Type of color scheme to generate
        
    Returns:
        Dictionary with color names and RGB tuples
    """
    # Base hue rotates with level for variety
    base_hue = (level * 30) % 360
    saturation = 0.7 + (level % 3) * 0.1  # Vary saturation
    value = 0.8 + (level % 2) * 0.15  # Vary brightness
    
    if scheme_type == ColorScheme.COMPLEMENTARY:
        # Complementary colors (opposite on color wheel)
        primary = hsv_to_rgb(base_hue, saturation, value)
        secondary = hsv_to_rgb((base_hue + 180) % 360, saturation, value * 0.7)
        accent = hsv_to_rgb((base_hue + 180) % 360, min(1.0, saturation + 0.2), min(1.0, value + 0.1))
        
    elif scheme_type == ColorScheme.ANALOGOUS:
        # Analogous colors (adjacent on color wheel)
        primary = hsv_to_rgb(base_hue, saturation, value)
        secondary = hsv_to_rgb((base_hue + 30) % 360, saturation * 0.8, value * 0.9)
        accent = hsv_to_rgb((base_hue - 30) % 360, saturation * 0.8, value * 0.9)
        
    elif scheme_type == ColorScheme.TRIADIC:
        # Triadic colors (120 degrees apart)
        primary = hsv_to_rgb(base_hue, saturation, value)
        secondary = hsv_to_rgb((base_hue + 120) % 360, saturation * 0.9, value * 0.85)
        accent = hsv_to_rgb((base_hue + 240) % 360, saturation * 0.9, value * 0.85)
        
    else:  # MONOCHROMATIC
        # Monochromatic (same hue, different saturation/value)
        primary = hsv_to_rgb(base_hue, saturation, value)
        secondary = hsv_to_rgb(base_hue, saturation * 0.6, value * 0.7)
        accent = hsv_to_rgb(base_hue, min(1.0, saturation + 0.2), min(1.0, value + 0.1))
    
    return {
        'obstacle': primary,
        'path': secondary,
        'goal': accent,
        'player': hsv_to_rgb((base_hue + 60) % 360, saturation * 0.9, value * 0.95)
    }


def simple_noise(x: int, y: int, seed: int) -> float:
    """
    Simple noise function for procedural generation.
    Uses a basic hash-based approach.
    """
    n = (x * 374761393 + y * 668265263 + seed) & 0x7FFFFFFF
    n = ((n << 13) ^ n) & 0x7FFFFFFF
    return ((n * (n * n * 15731 + 789221) + 1376312589) & 0x7FFFFFFF) / 2147483648.0


def generate_procedural_obstacles(grid_size: int, num_obstacles: int, pattern_type: str, 
                                  player_pos: List[int], goal_pos: List[int]) -> Set[Tuple[int, int]]:
    """
    Generate obstacles using procedural art algorithms.
    
    Args:
        grid_size: Size of the grid
        num_obstacles: Target number of obstacles
        pattern_type: Type of pattern ('noise', 'cellular', 'spiral', 'radial', 'wave')
        player_pos: Player starting position
        goal_pos: Goal position
        
    Returns:
        Set of obstacle coordinates
    """
    obstacles: Set[Tuple[int, int]] = set()
    seed = random.randint(0, 10000)
    
    if pattern_type == 'noise':
        # Perlin-like noise pattern
        threshold = 0.3 + (num_obstacles / (grid_size * grid_size)) * 0.4
        for y in range(grid_size):
            for x in range(grid_size):
                if (x, y) == tuple(player_pos) or (x, y) == tuple(goal_pos):
                    continue
                # Multi-octave noise
                noise_val = (simple_noise(x, y, seed) + 
                            simple_noise(x * 2, y * 2, seed + 1) * 0.5 +
                            simple_noise(x * 4, y * 4, seed + 2) * 0.25) / 1.75
                if noise_val > threshold:
                    obstacles.add((x, y))
    
    elif pattern_type == 'cellular':
        # Cellular automata pattern
        # First pass: random seed
        grid = [[random.random() < 0.4 for _ in range(grid_size)] for _ in range(grid_size)]
        # Apply cellular automata rules
        for _ in range(3):
            new_grid = [[False] * grid_size for _ in range(grid_size)]
            for y in range(grid_size):
                for x in range(grid_size):
                    if (x, y) == tuple(player_pos) or (x, y) == tuple(goal_pos):
                        continue
                    neighbors = sum(1 for dx, dy in DIRECTIONS 
                                  if 0 <= x + dx < grid_size and 0 <= y + dy < grid_size 
                                  and grid[y + dy][x + dx])
                    new_grid[y][x] = grid[y][x] and neighbors >= 2 or neighbors >= 4
            grid = new_grid
        # Convert to obstacle set
        for y in range(grid_size):
            for x in range(grid_size):
                if grid[y][x] and (x, y) != tuple(player_pos) and (x, y) != tuple(goal_pos):
                    obstacles.add((x, y))
    
    elif pattern_type == 'spiral':
        # Spiral pattern (less dense)
        center_x, center_y = grid_size // 2, grid_size // 2
        angle_step = 1.0  # Larger step
        radius_step = 0.5  # Larger step
        for i in range(num_obstacles):
            angle = i * angle_step
            radius = i * radius_step
            x = int(center_x + radius * math.cos(angle))
            y = int(center_y + radius * math.sin(angle))
            if 0 <= x < grid_size and 0 <= y < grid_size:
                if (x, y) != tuple(player_pos) and (x, y) != tuple(goal_pos):
                    obstacles.add((x, y))
                    if len(obstacles) >= num_obstacles:
                        break
    
    elif pattern_type == 'radial':
        # Radial pattern from center (less dense)
        center_x, center_y = grid_size // 2, grid_size // 2
        for angle in range(0, 360, 30):  # Wider angle spacing
            for radius in range(2, grid_size // 2, 3):  # Wider radius spacing
                x = int(center_x + radius * math.cos(math.radians(angle)))
                y = int(center_y + radius * math.sin(math.radians(angle)))
                if 0 <= x < grid_size and 0 <= y < grid_size:
                    if (x, y) != tuple(player_pos) and (x, y) != tuple(goal_pos):
                        obstacles.add((x, y))
                        if len(obstacles) >= num_obstacles:
                            break
                if len(obstacles) >= num_obstacles:
                    break
    
    elif pattern_type == 'wave':
        # Wave pattern (less dense)
        for y in range(grid_size):
            wave_offset = int(3 * math.sin(y * 0.5))
            for x in range(grid_size):
                if (x + wave_offset) % 5 == 0:  # Wider spacing
                    if (x, y) != tuple(player_pos) and (x, y) != tuple(goal_pos):
                        obstacles.add((x, y))
                        if len(obstacles) >= num_obstacles:
                            break
            if len(obstacles) >= num_obstacles:
                break
    
    # Apply random geometric transform (rotation / flip) to vary layouts
    def transform(pos: Tuple[int, int], rot: int, flip: bool) -> Tuple[int, int]:
        x, y = pos
        if rot == 1:
            x, y = y, grid_size - 1 - x
        elif rot == 2:
            x, y = grid_size - 1 - x, grid_size - 1 - y
        elif rot == 3:
            x, y = grid_size - 1 - y, x
        if flip:
            x = grid_size - 1 - x
        return (x, y)
    
    rotation = random.randint(0, 3)
    flip = random.random() < 0.5
    transformed: Set[Tuple[int, int]] = set()
    for pos in obstacles:
        tpos = transform(pos, rotation, flip)
        if tpos != tuple(player_pos) and tpos != tuple(goal_pos):
            transformed.add(tpos)
    obstacles = transformed
    
    # Ensure we hit the requested obstacle count by topping up with random cells
    attempts = 0
    max_attempts = grid_size * grid_size * 4
    while len(obstacles) < num_obstacles and attempts < max_attempts:
        attempts += 1
        rx = random.randint(0, grid_size - 1)
        ry = random.randint(0, grid_size - 1)
        if (rx, ry) in obstacles or (rx, ry) == tuple(player_pos) or (rx, ry) == tuple(goal_pos):
            continue
        obstacles.add((rx, ry))
    
    return obstacles


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def get_screen_dimensions() -> Tuple[int, int]:
    """
    Get screen dimensions for fullscreen.
    
    Returns:
        Tuple of (screen_width, screen_height)
    """
    # Create a temporary display to get screen info
    temp_screen = pygame.display.set_mode((1, 1), pygame.HIDDEN)
    screen_info = pygame.display.Info()
    width, height = screen_info.current_w, screen_info.current_h
    pygame.quit()
    pygame.init()
    return width, height


def calculate_cell_size(grid_size: int, available_width: int, available_height: int) -> int:
    """
    Calculate cell size to fit grid within available space.
    
    Args:
        grid_size: Size of the grid (number of cells per side)
        available_width: Available width for the grid
        available_height: Available height for the grid
        
    Returns:
        Cell size in pixels
    """
    # Use the smaller dimension to ensure grid fits
    cell_size = min(available_width, available_height) // grid_size
    return max(1, cell_size)  # Ensure at least 1 pixel


# Initialize fonts
font: pygame.font.Font = pygame.font.SysFont(FONT_NAME, FONT_SIZE_LARGE)
medium_font: pygame.font.Font = pygame.font.SysFont(FONT_NAME, FONT_SIZE_MEDIUM)
small_font: pygame.font.Font = pygame.font.SysFont(FONT_NAME, FONT_SIZE_SMALL)


# ============================================================================
# PARTICLE CLASS
# ============================================================================

class Particle:
    """Represents a visual particle effect."""
    
    def __init__(self, x: float, y: float, color: Tuple[int, int, int]) -> None:
        """
        Initialize a particle.
        
        Args:
            x: Initial x position
            y: Initial y position
            color: RGB color tuple
        """
        self.x: float = x
        self.y: float = y
        self.color: Tuple[int, int, int] = color
        self.size: float = random.randint(PARTICLE_MIN_SIZE, PARTICLE_MAX_SIZE)
        self.speed: float = random.uniform(PARTICLE_MIN_SPEED, PARTICLE_MAX_SPEED)
        self.angle: float = random.uniform(0, 2 * math.pi)
        self.life: int = random.randint(PARTICLE_MIN_LIFE, PARTICLE_MAX_LIFE)
        
    def update(self) -> bool:
        """
        Update particle position and life.
        
        Returns:
            True if particle is still alive, False otherwise
        """
        self.x += math.cos(self.angle) * self.speed
        self.y += math.sin(self.angle) * self.speed
        self.life -= 1
        self.size = max(0, self.size - PARTICLE_SIZE_DECAY)
        return self.life > 0 and self.size > 0
    
    def draw(self, surface: pygame.Surface) -> None:
        """
        Draw the particle on the surface.
        
        Args:
            surface: Pygame surface to draw on
        """
        pygame.draw.circle(
            surface,
            self.color,
            (int(self.x), int(self.y)),
            int(self.size)
        )


# ============================================================================
# SOUND MANAGER CLASS
# ============================================================================

class SoundManager:
    """Manages game sounds and background music."""
    
    def __init__(self) -> None:
        """Initialize the sound manager and load sounds."""
        self.mixer_ok = False
        try:
            mixer.init()
            self.mixer_ok = True
        except Exception:
            # Audio device unavailable; proceed without sound
            self.mixer_ok = False
        self.sounds: Dict[str, Optional[pygame.mixer.Sound]] = {}
        self.music_playing: bool = False
        self.load_sounds()
    
    def load_sounds(self) -> None:
        """Load sound files from the sounds directory."""
        if not self.mixer_ok:
            return
        # Create sounds directory if it doesn't exist
        if not os.path.exists(SOUNDS_DIR):
            os.makedirs(SOUNDS_DIR)
            print(f"Please add sound files to the '{SOUNDS_DIR}' directory:")
            print("- sounds/move.wav (for movement)")
            print("- sounds/win.wav (for winning)")
            print("- sounds/lose.wav (for losing)")
            print("- sounds/background.wav (for background music)")
            return
            
        try:
            # Try to load sounds, but don't crash if they're missing
            sound_files = {
                'move': 'move.wav',
                'win': 'win.wav',
                'lose': 'lose.wav'
            }
            
            for sound_name, filename in sound_files.items():
                filepath = os.path.join(SOUNDS_DIR, filename)
                self.sounds[sound_name] = (
                    mixer.Sound(filepath) if os.path.exists(filepath) else None
                )
            
            # Set volume for sounds
            for sound in self.sounds.values():
                if sound:
                    sound.set_volume(SOUND_VOLUME)
            
            # Background music
            music_path = os.path.join(SOUNDS_DIR, 'background.wav')
            if os.path.exists(music_path):
                mixer.music.load(music_path)
                mixer.music.set_volume(MUSIC_VOLUME)
                self.play_music()
        except Exception as e:
            print(f"Error loading sounds: {e}")
    
    def play_sound(self, sound_name: str) -> None:
        """
        Play a sound effect.
        
        Args:
            sound_name: Name of the sound to play
        """
        if sound_name in self.sounds and self.sounds[sound_name]:
            try:
                self.sounds[sound_name].play()
            except (pygame.error, AttributeError):
                # Silently fail for sound playback errors (non-critical)
                pass
    
    def play_music(self) -> None:
        """Start playing background music in a loop."""
        if not self.music_playing:
            try:
                mixer.music.play(MUSIC_LOOP)
                self.music_playing = True
            except (pygame.error, AttributeError):
                # Silently fail for music playback errors (non-critical)
                pass
    
    def stop_music(self) -> None:
        """Stop the background music."""
        if self.music_playing:
            try:
                mixer.music.stop()
                self.music_playing = False
            except (pygame.error, AttributeError):
                # Silently fail for music stop errors (non-critical)
                pass


# ============================================================================
# GAME CLASS
# ============================================================================

class Game:
    """Main game class managing game state and logic."""
    _shared_sound_manager: Optional[SoundManager] = None
    _global_pokemon_cache: Dict[str, Optional[pygame.Surface]] = {}
    _global_type_sprites: Dict[str, Optional[pygame.Surface]] = {}
    _global_player_sprite: Optional[pygame.Surface] = None
    _global_player_fetched: bool = False
    _global_ditto_surface: Optional[pygame.Surface] = None
    _global_ditto_attempted: bool = False
    _global_type_sprites_attempted: bool = False
    _global_pool_sprites_attempted: bool = False
    _global_flag_surface: Optional[pygame.Surface] = None
    _global_flag_attempted: bool = False
    
    def __init__(self, level: int = 1) -> None:
        """
        Initialize the game.
        
        Args:
            level: Starting level (default: 1)
        """
        self.level: int = level
        self.grid_size: int = BASE_GRID_SIZE + (level - 1) * GRID_GROWTH_PER_LEVEL
        # Cell size will be calculated dynamically based on screen size
        self.cell_size: int = 55  # Initial value, will be updated
        self.particles: List[Particle] = []
        self.effect_timer: int = 0
        self.victory_effect: bool = False
        if Game._shared_sound_manager is None:
            Game._shared_sound_manager = SoundManager()
        self.sound_manager: SoundManager = Game._shared_sound_manager
        self.obstacle_types: Dict[Tuple[int, int], str] = {}
        self.collectibles: Set[Tuple[int, int]] = set()
        self.type_badges: Set[str] = set()
        self.encounter_text: str = ""
        self.encounter_timer: int = 0
        self.ditto_surface = Game._global_ditto_surface
        self._ditto_fetch_attempted: bool = Game._global_ditto_attempted
        self.player_sprite = Game._global_player_sprite
        self._player_fetch_attempted: bool = Game._global_player_fetched
        self.type_sprites = Game._global_type_sprites
        self._type_sprites_attempted: bool = Game._global_type_sprites_attempted
        self.pokemon_sprite_cache = Game._global_pokemon_cache
        self._pool_sprites_attempted: bool = Game._global_pool_sprites_attempted
        self.flag_surface: Optional[pygame.Surface] = Game._global_flag_surface
        self._flag_attempted: bool = Game._global_flag_attempted
        self.obstacle_pokemon: Dict[Tuple[int, int], str] = {}
        
        # Color theory integration - generate color scheme based on level
        scheme_types = [ColorScheme.COMPLEMENTARY, ColorScheme.ANALOGOUS, 
                       ColorScheme.TRIADIC, ColorScheme.MONOCHROMATIC]
        self.color_scheme_type = scheme_types[(level - 1) % len(scheme_types)]
        self.color_scheme: Dict[str, Tuple[int, int, int]] = generate_color_scheme(
            level, self.color_scheme_type
        )
        
        # Procedural art pattern selection
        self.obstacle_pattern = random.choice(PATTERN_TYPES)
        
        self.reset_game()
        
    def reset_game(self) -> None:
        """Reset the game state and generate a new level."""
        # Initialize game state
        self.grid: List[List[Tuple[int, int, int]]] = [
            [WHITE for _ in range(self.grid_size)] for _ in range(self.grid_size)
        ]
        self.player_pos: List[int] = [0, 0]  # Start at top-left
        self.goal_pos: List[int] = [self.grid_size - 1, self.grid_size - 1]  # Goal at bottom-right
        self.game_over: bool = False
        self.win: bool = False
        self.paused: bool = False
        self._paused_at: float = 0.0
        self.message: str = f"Level {self.level}"
        self.message_timer: int = MESSAGE_DISPLAY_FRAMES
        self.score: int = 0
        self.moves: int = 0
        self.best_score: int = load_best_score()
        self.should_restart: bool = False  # Flag to trigger automatic restart after lose message
        self.obstacle_types.clear()
        self.obstacle_pokemon.clear()
        self.collectibles.clear()
        self.type_badges.clear()
        self.encounter_text = ""
        self.encounter_timer = 0
        
        # Initialize time and move limits
        self.time_limit: float = float(max(
            MIN_TIME_LIMIT_SECONDS,
            BASE_TIME_LIMIT_SECONDS - (self.level - 1) * TIME_LIMIT_DECREASE_PER_LEVEL
        ))
        self.time_remaining: float = self.time_limit  # Time in seconds
        # Calculate moves based on grid size for better scaling
        self.max_moves: int = int(self.grid_size * MOVE_LIMIT_MULTIPLIER)
        self.start_time: float = pygame.time.get_ticks() / 1000.0  # Start time in seconds
        
        # Fetch ditto sprite once per game instance
        if not self._ditto_fetch_attempted:
            self._load_ditto_sprite()
        if not self._player_fetch_attempted:
            self._load_player_sprite()
        if not self._type_sprites_attempted:
            self._load_type_sprites()
        if not self._pool_sprites_attempted:
            self._load_pokemon_pool_sprites()
        if not self._flag_attempted:
            self._load_flag_sprite()
        
        # Generate obstacles with path validation
        self._generate_obstacles()
        self._assign_obstacle_pokemon()
        self._place_collectibles()
        
        # Mark starting position as visited (use color scheme path color)
        self.grid[self.player_pos[1]][self.player_pos[0]] = self.color_scheme['path']
    
    def _generate_obstacles(self) -> None:
        """Generate obstacles ensuring a valid path exists."""
        min_obstacles = self.grid_size * MIN_OBSTACLES_MULTIPLIER
        
        # Calculate number of obstacles with exponential growth
        density_jitter = random.uniform(-0.04, 0.04)
        target_density = min(
            0.92,
            max(0.30, BASE_OBSTACLE_PERCENTAGE + (self.level - 1) * OBSTACLE_INCREASE_PER_LEVEL + density_jitter)
        )
        num_obstacles = max(min_obstacles, int((self.grid_size * self.grid_size) * target_density))
        
        # Ensure there's always a path to the goal - use iterative retry instead of recursion
        retry_count = 0
        path_found = False
        
        while not path_found and retry_count < MAX_PATH_RETRIES:
            # Bail out if generation is taking too long (safety against black screen)
            if time.time() - self.start_time > 2.0:
                break
            # Use procedural art generation for obstacles (with time guard)
            attempt_tweak = random.randint(-self.grid_size, self.grid_size)
            attempt_obstacles = max(min_obstacles, num_obstacles + attempt_tweak)
            self.red_tiles = generate_procedural_obstacles(
                self.grid_size, 
                attempt_obstacles, 
                random.choice(PATTERN_TYPES),
                self.player_pos,
                self.goal_pos
            )
            
            # Check if path is available
            if self.is_path_available():
                path_found = True
                # Always carve a varied path, then re-densify
                self._finalize_obstacles(num_obstacles)
            else:
                retry_count += 1
                # Reduce obstacle count after the first couple of failures
                if retry_count >= 2:
                    num_obstacles = max(
                        min_obstacles,
                        int(num_obstacles * OBSTACLE_REDUCTION_ON_RETRY)
                    )
        
        # If we still don't have a path after max retries, ensure path exists
        if not path_found:
            # Try with simpler wave pattern and fewer obstacles
            num_obstacles = min_obstacles
            self.red_tiles = generate_procedural_obstacles(
                self.grid_size,
                num_obstacles,
                'wave',  # Simple pattern as fallback
                self.player_pos,
                self.goal_pos
            )
            # If still no path, remove obstacles until path exists
            if not self.is_path_available():
                self._ensure_path_exists()
            else:
                self._finalize_obstacles(num_obstacles)
    
    def _assign_obstacle_pokemon(self) -> None:
        """Assign random Pokémon to each obstacle for sprites and flavor."""
        self.obstacle_types = {}
        self.obstacle_pokemon = {}
        pool = POKEMON_POOL.copy()
        random.shuffle(pool)
        for idx, pos in enumerate(self.red_tiles):
            poke_name = pool[idx % len(pool)]
            self.obstacle_pokemon[pos] = poke_name
            # store name also in obstacle_types for existing messaging
            self.obstacle_types[pos] = poke_name
    
    def _place_collectibles(self) -> None:
        """Place Poké Ball collectibles on safe tiles."""
        self.collectibles = set()
        target = max(1, self.grid_size // COLLECTIBLE_PER_ROWS)
        attempts = 0
        max_attempts = 200
        while len(self.collectibles) < target and attempts < max_attempts:
            attempts += 1
            x = random.randint(0, self.grid_size - 1)
            y = random.randint(0, self.grid_size - 1)
            pos = (x, y)
            if (pos not in self.red_tiles and
                pos not in self.collectibles and
                pos != tuple(self.player_pos) and
                pos != tuple(self.goal_pos)):
                self.collectibles.add(pos)
    
    def _fetch_sprite(self, name: str) -> Optional[pygame.Surface]:
        """Generic sprite fetcher with caching at the game level."""
        if not POKEMON_FETCH_ENABLED:
            return None
        if name in Game._global_pokemon_cache:
            return Game._global_pokemon_cache[name]
        try:
            resp = requests.get(f"{POKEAPI_BASE}{name}", timeout=2)
            resp.raise_for_status()
            data = resp.json()
            sprite_url = data.get("sprites", {}).get("front_default")
            if not sprite_url:
                Game._global_pokemon_cache[name] = None
                return None
            img_resp = requests.get(sprite_url, timeout=2)
            img_resp.raise_for_status()
            image_bytes = io.BytesIO(img_resp.content)
            surf = pygame.image.load(image_bytes).convert_alpha()
            Game._global_pokemon_cache[name] = surf
            return surf
        except Exception:
            Game._global_pokemon_cache[name] = None
            return None

    def _fetch_image_from_url(self, url: str) -> Optional[pygame.Surface]:
        """Fetch an arbitrary image from a direct URL; cached globally by url."""
        if not POKEMON_FETCH_ENABLED:
            return None
        if url in Game._global_pokemon_cache:
            return Game._global_pokemon_cache[url]
        try:
            resp = requests.get(url, timeout=2)
            resp.raise_for_status()
            image_bytes = io.BytesIO(resp.content)
            surf = pygame.image.load(image_bytes).convert_alpha()
            Game._global_pokemon_cache[url] = surf
            return surf
        except Exception:
            Game._global_pokemon_cache[url] = None
            return None

    def _load_local_sprite(self, path: str) -> Optional[pygame.Surface]:
        """Load a sprite from the local filesystem with caching."""
        if path in Game._global_pokemon_cache:
            return Game._global_pokemon_cache[path]
        try:
            if os.path.exists(path):
                surf = pygame.image.load(path).convert_alpha()
                Game._global_pokemon_cache[path] = surf
                return surf
        except Exception:
            pass
        Game._global_pokemon_cache[path] = None
        return None

    def _load_first_existing_local_sprite(self, candidates: List[Tuple[str, ...]]) -> Optional[pygame.Surface]:
        """Try multiple relative paths (from file dir) and return the first that loads."""
        base_dir = os.path.dirname(os.path.abspath(__file__))
        for parts in candidates:
            full_path = os.path.join(base_dir, *parts)
            sprite = self._load_local_sprite(full_path)
            if sprite:
                return sprite
        return None
    
    def _load_pokemon_pool_sprites(self) -> None:
        """Preload sprites for the obstacle pool."""
        if Game._global_pool_sprites_attempted:
            self.pokemon_sprite_cache = Game._global_pokemon_cache
            return
        self._pool_sprites_attempted = True
        for name in POKEMON_POOL:
            if name not in Game._global_pokemon_cache:
                Game._global_pokemon_cache[name] = self._fetch_sprite(name)
        self.pokemon_sprite_cache = Game._global_pokemon_cache
        Game._global_pool_sprites_attempted = True

    def _load_ditto_sprite(self) -> None:
        """Fetch Ditto sprite from PokéAPI; fails gracefully offline."""
        if Game._global_ditto_attempted:
            self.ditto_surface = Game._global_ditto_surface
            return
        if not POKEMON_FETCH_ENABLED:
            Game._global_ditto_attempted = True
            self._ditto_fetch_attempted = True
            self.ditto_surface = None
            return
        self._ditto_fetch_attempted = True
        try:
            resp = requests.get(POKEAPI_ENDPOINT, timeout=2)
            resp.raise_for_status()
            data = resp.json()
            sprite_url = data.get("sprites", {}).get("front_default")
            if not sprite_url:
                Game._global_ditto_attempted = True
                return
            img_resp = requests.get(sprite_url, timeout=2)
            img_resp.raise_for_status()
            image_bytes = io.BytesIO(img_resp.content)
            surf = pygame.image.load(image_bytes).convert_alpha()
            Game._global_ditto_surface = surf
            Game._global_ditto_attempted = True
            self.ditto_surface = surf
        except Exception:
            Game._global_ditto_surface = None
            Game._global_ditto_attempted = True
            self.ditto_surface = None
    
    def _load_player_sprite(self) -> None:
        """Fetch player trainer Pokémon sprite (uses PLAYER_POKEMON)."""
        if Game._global_player_fetched:
            self.player_sprite = Game._global_player_sprite
            return
        self._player_fetch_attempted = True
        sprite = None
        sprite = self._load_first_existing_local_sprite(ASH_SPRITE_CANDIDATES)
        if sprite is None and ASH_SPRITE_URL:
            sprite = self._fetch_image_from_url(ASH_SPRITE_URL)
        if sprite is None:
            sprite = self._create_ash_sprite()
        if sprite is None:
            sprite = self._fetch_sprite(PLAYER_POKEMON)
        self.player_sprite = sprite
        Game._global_player_sprite = sprite
        Game._global_player_fetched = True

    def _create_ash_sprite(self) -> Optional[pygame.Surface]:
        """Create a simple Ash-like trainer sprite procedurally (no network)."""
        try:
            width, height = 28, 32
            surf = pygame.Surface((width, height), pygame.SRCALPHA)
            # Hat
            pygame.draw.rect(surf, (210, 30, 30), pygame.Rect(4, 0, 20, 7), border_radius=2)
            pygame.draw.rect(surf, (250, 250, 250), pygame.Rect(6, 2, 16, 3))
            pygame.draw.rect(surf, (30, 30, 30), pygame.Rect(6, 5, 16, 2))
            # Face
            pygame.draw.rect(surf, (240, 215, 190), pygame.Rect(8, 7, 12, 10), border_radius=3)
            pygame.draw.rect(surf, (40, 40, 40), pygame.Rect(10, 9, 2, 2))
            pygame.draw.rect(surf, (40, 40, 40), pygame.Rect(16, 9, 2, 2))
            pygame.draw.rect(surf, (200, 80, 80), pygame.Rect(12, 13, 4, 2))
            # Hair edges
            pygame.draw.rect(surf, (40, 40, 40), pygame.Rect(6, 7, 2, 10))
            pygame.draw.rect(surf, (40, 40, 40), pygame.Rect(20, 7, 2, 10))
            # Jacket
            pygame.draw.rect(surf, (30, 90, 180), pygame.Rect(6, 17, 16, 10), border_radius=3)
            pygame.draw.rect(surf, (20, 60, 130), pygame.Rect(6, 22, 16, 5), border_radius=2)
            pygame.draw.rect(surf, (245, 240, 230), pygame.Rect(12, 17, 4, 10))
            # Gloves
            pygame.draw.rect(surf, (20, 140, 60), pygame.Rect(4, 19, 4, 6), border_radius=2)
            pygame.draw.rect(surf, (20, 140, 60), pygame.Rect(20, 19, 4, 6), border_radius=2)
            # Pants
            pygame.draw.rect(surf, (40, 40, 80), pygame.Rect(8, 27, 12, 5))
            pygame.draw.rect(surf, (20, 20, 50), pygame.Rect(8, 30, 12, 2))
            # Shoes
            pygame.draw.rect(surf, (200, 200, 200), pygame.Rect(6, 31, 6, 1))
            pygame.draw.rect(surf, (200, 200, 200), pygame.Rect(16, 31, 6, 1))
            return surf
        except Exception:
            return None
    
    def _load_type_sprites(self) -> None:
        """Fetch sprites for obstacle types."""
        if Game._global_type_sprites_attempted:
            self.type_sprites = Game._global_type_sprites
            return
        self._type_sprites_attempted = True
        for type_name, poke_name in TYPE_POKEMON_SPRITES.items():
            Game._global_type_sprites[type_name] = self._fetch_sprite(poke_name)
        self.type_sprites = Game._global_type_sprites
        Game._global_type_sprites_attempted = True

    def _load_flag_sprite(self) -> None:
        """Render a checkered flag for the goal; cached globally."""
        if Game._global_flag_attempted:
            self.flag_surface = Game._global_flag_surface
            return
        Game._global_flag_attempted = True
        try:
            size = max(24, self.cell_size)
            flag_font = pygame.font.SysFont(FONT_NAME, size, bold=True)
            surf = flag_font.render(FLAG_EMOJI, True, (255, 255, 255))
            Game._global_flag_surface = surf
            self.flag_surface = surf
        except Exception:
            Game._global_flag_surface = None
            self.flag_surface = None
    
    def is_path_available(self) -> bool:
        """
        Check if there's a valid path from start to goal using BFS.
        
        Returns:
            True if a path exists, False otherwise
        """
        visited: Set[Tuple[int, int]] = set()
        queue: List[Tuple[int, int]] = [tuple(self.player_pos)]
        
        while queue:
            x, y = queue.pop(0)
            if [x, y] == self.goal_pos:
                return True
                
            if (x, y) in visited:
                continue
                
            visited.add((x, y))
            
            # Check all four directions
            dirs = DIRECTIONS.copy()
            random.shuffle(dirs)
            for dx, dy in dirs:
                nx, ny = x + dx, y + dy
                if (0 <= nx < self.grid_size and 0 <= ny < self.grid_size and
                    (nx, ny) not in self.red_tiles and
                    (nx, ny) not in visited):
                    queue.append((nx, ny))
        
        return False
    
    def _find_path(self) -> Optional[List[Tuple[int, int]]]:
        """Find a path from start to goal using BFS; return list of coords or None."""
        visited: Set[Tuple[int, int]] = set()
        queue: List[Tuple[int, int]] = [tuple(self.player_pos)]
        parent: Dict[Tuple[int, int], Optional[Tuple[int, int]]] = {tuple(self.player_pos): None}
        
        while queue:
            x, y = queue.pop(0)
            if [x, y] == self.goal_pos:
                # reconstruct path
                path: List[Tuple[int, int]] = []
                cur: Optional[Tuple[int, int]] = (x, y)
                while cur is not None:
                    path.append(cur)
                    cur = parent[cur]
                return list(reversed(path))
            
            if (x, y) in visited:
                continue
            visited.add((x, y))
            
            dirs = DIRECTIONS.copy()
            random.shuffle(dirs)
            for dx, dy in dirs:
                nx, ny = x + dx, y + dy
                if (0 <= nx < self.grid_size and 0 <= ny < self.grid_size and
                    (nx, ny) not in self.red_tiles and
                    (nx, ny) not in visited and
                    (nx, ny) not in parent):
                    parent[(nx, ny)] = (x, y)
                    queue.append((nx, ny))
        return None
    
    def _generate_winding_path(self) -> Optional[List[Tuple[int, int]]]:
        """
        Generate a winding path from start to goal by randomized DFS with a light goal bias.
        Produces a longer, more interesting route than straight lines.
        """
        start = tuple(self.player_pos)
        goal = tuple(self.goal_pos)
        stack: List[Tuple[int, int]] = [start]
        visited: Set[Tuple[int, int]] = {start}
        max_steps = self.grid_size * self.grid_size * 2
        
        def manhattan(a: Tuple[int, int], b: Tuple[int, int]) -> int:
            return abs(a[0] - b[0]) + abs(a[1] - b[1])
        
        while stack and len(visited) < max_steps:
            x, y = stack[-1]
            if (x, y) == goal:
                return stack.copy()
            
            neighbors: List[Tuple[int, int]] = []
            for dx, dy in DIRECTIONS:
                nx, ny = x + dx, y + dy
                if 0 <= nx < self.grid_size and 0 <= ny < self.grid_size:
                    if (nx, ny) not in visited:
                        score = manhattan((nx, ny), goal) + random.randint(0, 3)
                        # Small bias to avoid overly straight lines
                        if dx == 0 or dy == 0:
                            score += 1
                        neighbors.append(((nx, ny), score))
            if neighbors:
                neighbors.sort(key=lambda item: item[1])
                # Pick one of the best few to keep variation
                pick_count = min(3, len(neighbors))
                choice = random.choice(neighbors[:pick_count])[0]
                visited.add(choice)
                stack.append(choice)
            else:
                stack.pop()
        
        return None
    
    def _finalize_obstacles(self, target_count: int) -> None:
        """
        Preserve a valid path and re-fill obstacles up to target_count without blocking it.
        Ensures difficulty while keeping solvability.
        """
        path = self._generate_winding_path() or self._find_path()
        if not path:
            return
        
        # Never allow obstacles on the solution path
        for spot in path:
            if spot in self.red_tiles:
                self.red_tiles.remove(spot)
        
        # Slightly widen the carved path to reduce single-tile corridors
        widened: Set[Tuple[int, int]] = set(path)
        for x, y in path:
            for dx, dy in DIRECTIONS:
                widened.add((x + dx, y + dy))
        for spot in list(self.red_tiles):
            if spot in widened:
                self.red_tiles.discard(spot)
        
        # Cap target to available cells excluding path
        max_obstacles = (self.grid_size * self.grid_size) - len(path) - 1
        desired = min(target_count, max_obstacles)
        
        attempts = 0
        max_attempts = self.grid_size * self.grid_size * 6
        path_set = set(path)
        while len(self.red_tiles) < desired and attempts < max_attempts:
            attempts += 1
            rx = random.randint(0, self.grid_size - 1)
            ry = random.randint(0, self.grid_size - 1)
            pos = (rx, ry)
            if pos in self.red_tiles or pos in path_set:
                continue
            if pos == tuple(self.player_pos) or pos == tuple(self.goal_pos):
                continue
            self.red_tiles.add(pos)
    
    def _ensure_path_exists(self) -> None:
        """
        Remove obstacles to ensure a valid path exists.
        Uses BFS to find a path and removes obstacles blocking it.
        """
        # Find a path using A* or simple BFS with obstacle removal
        visited: Set[Tuple[int, int]] = set()
        queue: List[Tuple[int, int]] = [tuple(self.player_pos)]
        parent: Dict[Tuple[int, int], Optional[Tuple[int, int]]] = {tuple(self.player_pos): None}
        
        # BFS to find path
        goal_reached = False
        while queue and not goal_reached:
            x, y = queue.pop(0)
            
            if [x, y] == self.goal_pos:
                goal_reached = True
                break
                
            if (x, y) in visited:
                continue
                
            visited.add((x, y))
            
            # Check all four directions
            for dx, dy in DIRECTIONS:
                nx, ny = x + dx, y + dy
                if (0 <= nx < self.grid_size and 0 <= ny < self.grid_size and
                    (nx, ny) not in visited):
                    # If it's an obstacle, remove it
                    if (nx, ny) in self.red_tiles:
                        self.red_tiles.remove((nx, ny))
                    queue.append((nx, ny))
                    if (nx, ny) not in parent:
                        parent[(nx, ny)] = (x, y)
        
        # If we still don't have a path, remove obstacles more aggressively
        if not self.is_path_available():
            # Remove obstacles in a straight line from start to goal
            start_x, start_y = self.player_pos
            goal_x, goal_y = self.goal_pos
            
            # Clear a path (diagonal + horizontal/vertical)
            for x in range(min(start_x, goal_x), max(start_x, goal_x) + 1):
                for y in range(min(start_y, goal_y), max(start_y, goal_y) + 1):
                    if (x, y) in self.red_tiles:
                        self.red_tiles.remove((x, y))
        
        # Ensure we still keep a healthy obstacle count (avoid wiping the board) but skip
        # extra winding-path work here for performance; just respect the existing layout.
        
        # Keep obstacle type map in sync
        self.obstacle_types = {pos: t for pos, t in self.obstacle_types.items() if pos in self.red_tiles}
        self.obstacle_pokemon = {pos: n for pos, n in self.obstacle_pokemon.items() if pos in self.red_tiles}
        
        # After carving, ensure we still have enough obstacles (without blocking the path)
        self._top_up_obstacles()

    def _top_up_obstacles(self) -> None:
        """Re-add obstacles if carving removed too many, while keeping a path clear."""
        min_keep = max(self.grid_size * MIN_OBSTACLES_MULTIPLIER,
                       int(self.grid_size * self.grid_size * 0.55))
        if len(self.red_tiles) >= min_keep:
            return
        
        path = self._find_path()
        path_set = set(path) if path else set()
        attempts = 0
        max_attempts = self.grid_size * self.grid_size * 6
        needed = min_keep - len(self.red_tiles)
        
        while needed > 0 and attempts < max_attempts:
            attempts += 1
            rx = random.randint(0, self.grid_size - 1)
            ry = random.randint(0, self.grid_size - 1)
            pos = (rx, ry)
            if pos in self.red_tiles or pos in path_set:
                continue
            if pos == tuple(self.player_pos) or pos == tuple(self.goal_pos):
                continue
            self.red_tiles.add(pos)
            needed -= 1
        
    def move_player(self, dx: int, dy: int) -> bool:
        """
        Move the player in the specified direction.
        
        Args:
            dx: Change in x direction (-1, 0, or 1)
            dy: Change in y direction (-1, 0, or 1)
            
        Returns:
            True if move was successful, False otherwise
        """
        if self.game_over:
            return False
            
        new_x = self.player_pos[0] + dx
        new_y = self.player_pos[1] + dy

        # Soft-block: stay put instead of ending the run on a wall bump
        if not (0 <= new_x < self.grid_size and 0 <= new_y < self.grid_size):
            self.show_message("Can't go that way")
            return False

        self.moves += 1
        
        # Check move limit
        if self.moves > self.max_moves:
            self.show_message(f"You Lose! Move limit reached ({self.max_moves} moves)")
            self.sound_manager.play_sound('lose')
            self.game_over = True
            self.should_restart = True
            return False
            
        # Check if player stepped on a red tile
        if (new_x, new_y) in self.red_tiles:
            obstacle_name = self.obstacle_pokemon.get((new_x, new_y), self.obstacle_types.get((new_x, new_y), "wild"))
            self.show_message(f"You Lose! {obstacle_name.title()} blocked you!")
            self.sound_manager.play_sound('lose')
            self.game_over = True
            self.should_restart = True
            return False
            
        # Create movement particles (position will be adjusted in draw_grid with offset)
        grid_x = (self.player_pos[0] + 0.5) * self.cell_size
        grid_y = (self.player_pos[1] + 0.5) * self.cell_size
        # Calculate offset for centering
        grid_width = self.grid_size * self.cell_size
        grid_height = self.grid_size * self.cell_size
        offset_x = (FIXED_WINDOW_WIDTH - grid_width) // 2
        offset_y = (FIXED_WINDOW_HEIGHT - grid_height) // 2
        self.create_particles(
            offset_x + grid_x,
            offset_y + grid_y,
            self.color_scheme['path'],
            MOVEMENT_PARTICLES
        )
        
        # Update player position and play sound
        self.player_pos = [new_x, new_y]
        self.sound_manager.play_sound('move')
        
        # Handle collectible pickup before encounter (reward for risk)
        self._handle_collectible((new_x, new_y))
        
        # Chance of wild encounter if adjacent to obstacles
        self._maybe_trigger_encounter()
        
        # Check for win condition
        if self.player_pos == self.goal_pos:
            self._handle_win()
            return True
        
        # Mark the new position as visited (use color scheme path color)
        self.grid[new_y][new_x] = self.color_scheme['path']
        return True
    
    def _handle_collectible(self, pos: Tuple[int, int]) -> None:
        """Grant bonuses when stepping on a Poké Ball collectible."""
        if pos not in self.collectibles:
            return
        self.collectibles.remove(pos)
        self.score += COLLECTIBLE_SCORE_BONUS
        self.time_limit += COLLECTIBLE_TIME_BONUS
        # Give a random badge for flavor/potential future logic
        badge = random.choice(TYPE_LIST)
        self.type_badges.add(badge)
        self.show_message(f"Found Poké Ball! +{COLLECTIBLE_SCORE_BONUS} pts, +{int(COLLECTIBLE_TIME_BONUS)}s, got {badge.title()} badge")
    
    def _maybe_trigger_encounter(self) -> None:
        """Roll for a wild encounter when adjacent to obstacles."""
        if self.game_over or self.win:
            return
        neighbors = []
        for dx, dy in DIRECTIONS:
            pos = (self.player_pos[0] + dx, self.player_pos[1] + dy)
            if pos in self.red_tiles:
                neighbors.append(pos)
        if not neighbors or random.random() > ENCOUNTER_CHANCE:
            return
        spot = random.choice(neighbors)
        type_name = self.obstacle_pokemon.get(spot, self.obstacle_types.get(spot, "wild"))
        self.time_limit = max(MIN_TIME_LIMIT_SECONDS, self.time_limit - ENCOUNTER_TIME_PENALTY)
        self.score = max(MIN_SCORE, self.score + ENCOUNTER_SCORE_BONUS)
        self.encounter_text = f"Wild {type_name.title()} Pokémon appeared! -{int(ENCOUNTER_TIME_PENALTY)}s +{ENCOUNTER_SCORE_BONUS}pts"
        self.encounter_timer = ENCOUNTER_POPUP_FRAMES
        self.sound_manager.play_sound('move')
    
    def _handle_win(self) -> None:
        """Handle win condition: calculate score and show victory effects."""
        self.win = True
        
        # Calculate score
        base_score = BASE_SCORE_MULTIPLIER * self.level
        move_penalty = min(self.moves * MOVE_PENALTY_MULTIPLIER, base_score - MIN_SCORE)
        self.score = max(base_score - move_penalty, MIN_SCORE)
        
        # Bonus for completing quickly
        optimal_moves = int(self.grid_size * OPTIMAL_MOVES_MULTIPLIER)
        if self.moves <= optimal_moves:
            self.score = int(self.score * SPEED_BONUS_MULTIPLIER)
        
        if self.score > self.best_score:
            self.best_score = self.score
            save_best_score(self.best_score)
        
        self.show_message(
            f"Level {self.level} Complete! Score: {self.score}",
            is_victory=True
        )
        
        # Create victory particles (within grid area)
        grid_width = self.grid_size * self.cell_size
        grid_height = self.grid_size * self.cell_size
        offset_x = (FIXED_WINDOW_WIDTH - grid_width) // 2
        offset_y = (FIXED_WINDOW_HEIGHT - grid_height) // 2
        for _ in range(VICTORY_PARTICLES):
            self.create_particles(
                offset_x + random.randint(0, grid_width),
                offset_y + random.randint(0, grid_height),
                random.choice(PARTICLE_COLORS)
            )
    
    def create_particles(self, x: float, y: float, color: Tuple[int, int, int],
                        count: int = 10) -> None:
        """
        Create particle effects at the specified location.
        
        Args:
            x: X position
            y: Y position
            color: RGB color tuple
            count: Number of particles to create
        """
        for _ in range(count):
            self.particles.append(Particle(x, y, color))
    
    def show_message(self, msg: str, is_victory: bool = False) -> None:
        """
        Display a message to the player.
        
        Args:
            msg: Message text
            is_victory: Whether this is a victory message
        """
        self.message = msg
        self.message_timer = MESSAGE_DISPLAY_FRAMES
        if is_victory:
            self.victory_effect = True
            self.effect_timer = VICTORY_EFFECT_FRAMES
            self.sound_manager.play_sound('win')
        elif "red" in msg.lower():
            self.sound_manager.play_sound('lose')
    
    def toggle_pause(self) -> None:
        """Pause or resume the run without burning the timer."""
        if self.game_over:
            return
        now = pygame.time.get_ticks() / 1000.0
        if self.paused:
            # Shift start time forward so paused duration is not counted
            self.start_time += now - self._paused_at
            self.paused = False
            self.message = ""
            self.message_timer = 0
        else:
            self._paused_at = now
            self.paused = True

    def update(self) -> None:
        """Update game state (particles, effects, timers, time limit)."""
        # Freeze gameplay and timers while paused
        if self.paused:
            return

        # Update time remaining if game is not over
        if not self.game_over and not self.win:
            current_time = pygame.time.get_ticks() / 1000.0
            elapsed_time = current_time - self.start_time
            self.time_remaining = max(0.0, self.time_limit - elapsed_time)
            
            # Check if time ran out
            if self.time_remaining <= 0:
                self.show_message("You Lose! Time's up!")
                self.sound_manager.play_sound('lose')
                self.game_over = True
                self.should_restart = True
        
        # Update particles
        self.particles = [p for p in self.particles if p.update()]
        
        # Handle victory effect
        if self.victory_effect:
            if self.effect_timer > 0:
                self.effect_timer -= 1
                # Create more particles during victory effect
                if random.random() < VICTORY_PARTICLE_SPAWN_CHANCE:
                    grid_width = self.grid_size * self.cell_size
                    grid_height = self.grid_size * self.cell_size
                    offset_x = (FIXED_WINDOW_WIDTH - grid_width) // 2
                    offset_y = (FIXED_WINDOW_HEIGHT - grid_height) // 2
                    self.create_particles(
                        offset_x + random.randint(0, grid_width),
                        offset_y + random.randint(0, grid_height),
                        random.choice(PARTICLE_COLORS),
                        random.randint(VICTORY_PARTICLE_MIN_COUNT, VICTORY_PARTICLE_MAX_COUNT)
                    )
            else:
                self.victory_effect = False
        
        # Update message timer
        if self.message_timer > 0:
            self.message_timer -= 1
            if self.message_timer == 0:
                self.message = ""
                # Auto-restart flag will be handled in main loop to restart from level 1
        
        # Update encounter popup timer
        if self.encounter_timer > 0:
            self.encounter_timer -= 1
            if self.encounter_timer == 0:
                self.encounter_text = ""


# ============================================================================
# DRAWING FUNCTIONS
# ============================================================================

def _draw_artistic_background(surface: pygame.Surface, offset_x: int, offset_y: int,
                              grid_width: int, grid_height: int) -> None:
    """Draw an artistic gradient background behind the grid (optimized)."""
    # Simple solid background with subtle border (much faster than pixel-by-pixel)
    bg_rect = pygame.Rect(offset_x - 2, offset_y - 2, grid_width + 4, grid_height + 4)
    pygame.draw.rect(surface, (245, 247, 250), bg_rect, border_radius=5)
    
    # Simple border (optimized)
    border_rect = pygame.Rect(offset_x - 3, offset_y - 3, grid_width + 6, grid_height + 6)
    pygame.draw.rect(surface, UI_BORDER, border_rect, width=2, border_radius=5)


def draw_grid(surface: pygame.Surface, game: Game, screen_width: int, screen_height: int) -> None:
    """
    Draw the game grid, player, goal, and UI with artistic elements.
    
    Args:
        surface: Pygame surface to draw on
        game: Game instance
        screen_width: Width of the screen
        screen_height: Height of the screen
    """
    # Calculate grid dimensions and center offset
    grid_width = game.grid_size * game.cell_size
    grid_height = game.grid_size * game.cell_size
    grid_area_height = FIXED_WINDOW_HEIGHT
    offset_x = (screen_width - grid_width) // 2
    offset_y = (grid_area_height - grid_height) // 2
    
    # Draw artistic background gradient
    _draw_artistic_background(surface, offset_x, offset_y, grid_width, grid_height)
    
    # Draw the grid with artistic styling
    for y in range(game.grid_size):
        for x in range(game.grid_size):
            # Add subtle grid animation when moving
            if (game.message_timer > 0 and
                random.random() < GRID_ANIMATION_CHANCE and
                not game.victory_effect):
                color_shift = random.randint(-COLOR_SHIFT_RANGE, COLOR_SHIFT_RANGE)
                cell_color = (
                    min(255, max(0, WHITE[0] + color_shift)),
                    min(255, max(0, WHITE[1] + color_shift)),
                    min(255, max(0, WHITE[2] + color_shift))
                )
                pygame.draw.rect(
                    surface,
                    cell_color,
                    (offset_x + x * game.cell_size, offset_y + y * game.cell_size, 
                     game.cell_size, game.cell_size)
                )
            
            rect = pygame.Rect(
                offset_x + x * game.cell_size,
                offset_y + y * game.cell_size,
                game.cell_size,
                game.cell_size
            )
            
            # Draw cell background with artistic styling using color scheme
            if [x, y] == game.player_pos:
                # Keep player cell clean so sprite isn't blocked by path paint
                _draw_artistic_cell(surface, rect, WHITE, is_path=False)
            elif (x, y) in game.red_tiles:
                # Use Pokémon sprite for obstacles if available
                poke_name = game.obstacle_pokemon.get((x, y))
                sprite = game.pokemon_sprite_cache.get(poke_name) if poke_name else None
                if sprite:
                    scaled = pygame.transform.smoothscale(sprite, (rect.width, rect.height))
                    surface.blit(scaled, rect.topleft)
                else:
                    _draw_artistic_cell(surface, rect, game.color_scheme['obstacle'], is_obstacle=True)
            elif game.win and [x, y] == game.goal_pos:
                # Use dynamic goal color from color scheme
                _draw_artistic_cell(surface, rect, game.color_scheme['goal'], is_goal=True)
            else:
                # Regular cells with subtle artistic effect
                cell_color = game.grid[y][x]
                # Use dynamic path color if it's a path
                if cell_color == game.color_scheme['path'] or cell_color == BLUE:
                    _draw_artistic_cell(surface, rect, game.color_scheme['path'], is_path=True)
                else:
                    _draw_artistic_cell(surface, rect, cell_color, is_path=False)
            
            # Draw collectible Poké Balls on top of safe tiles
            if (x, y) in game.collectibles:
                center = (rect.centerx, rect.centery)
                radius = max(4, game.cell_size // 6)
                pygame.draw.circle(surface, (255, 255, 255), center, radius)
                pygame.draw.circle(surface, (200, 0, 0), center, radius, width=2)
                pygame.draw.circle(surface, (0, 0, 0), center, 2)
                
            # Artistic grid lines
            pygame.draw.rect(surface, UI_BORDER, rect, 1)
    
    # Draw particles behind player
    for particle in game.particles:
        particle.draw(surface)
    
    # Draw player
    _draw_player(surface, game, offset_x, offset_y)
    
    # Draw goal
    _draw_goal(surface, game, offset_x, offset_y)
    
    # Draw UI
    _draw_ui(surface, game, grid_height, screen_width)


def _draw_artistic_cell(surface: pygame.Surface, rect: pygame.Rect, color: Tuple[int, int, int],
                       is_obstacle: bool = False, is_goal: bool = False, is_path: bool = False) -> None:
    """Draw a cell with optimized artistic styling."""
    # Base cell
    pygame.draw.rect(surface, color, rect, border_radius=2)
    
    # Add simple artistic effects (optimized - no pixel loops)
    if is_obstacle:
        # Simple diagonal line pattern (optimized)
        if rect.width > 10:  # Only draw pattern if cell is large enough
            pygame.draw.line(surface, (200, 50, 50), rect.topleft, rect.bottomright, 1)
            pygame.draw.line(surface, (200, 50, 50), (rect.left, rect.bottom), (rect.right, rect.top), 1)
    elif is_path:
        # Simple highlight circle (much faster than gradient)
        center = (rect.centerx, rect.centery)
        radius = min(rect.width, rect.height) // 4
        highlight_surface = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
        # Use the passed color for path highlighting
        pygame.draw.circle(highlight_surface, (*color[:3], 40), center, radius)
        surface.blit(highlight_surface, rect.topleft)
    elif is_goal:
        # Simple sparkle effect
        center = (rect.centerx, rect.centery)
        sparkle_surface = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
        pygame.draw.circle(sparkle_surface, (*GREEN, 50), center, min(rect.width, rect.height) // 3)
        surface.blit(sparkle_surface, rect.topleft)


def _draw_player(surface: pygame.Surface, game: Game, offset_x: int, offset_y: int) -> None:
    """Draw the player with optimized artistic pulsing effect."""
    pulse = 0
    if game.message_timer > 0:
        pulse = math.sin(pygame.time.get_ticks() * PULSE_SPEED_PLAYER) * PULSE_AMPLITUDE_PLAYER
    # Add gentle bobbing to give sprite motion
    bob = int(math.sin(pygame.time.get_ticks() * 0.008) * max(1, game.cell_size * 0.08))
    
    player_size = game.cell_size // 2 + int(pulse)
    player_rect = pygame.Rect(
        offset_x + game.player_pos[0] * game.cell_size + (game.cell_size - player_size) // 2,
        offset_y + game.player_pos[1] * game.cell_size + (game.cell_size - player_size) // 2 + bob,
        player_size,
        player_size
    )
    
    # Draw simple glow (optimized - single layer)
    if game.victory_effect:
        glow_rect = player_rect.inflate(GLOW_INFLATE, GLOW_INFLATE)
        glow_surface = pygame.Surface(
            (glow_rect.width, glow_rect.height),
            pygame.SRCALPHA
        )
        pygame.draw.rect(
            glow_surface,
            (*YELLOW, GLOW_ALPHA_VICTORY),
            (0, 0, glow_rect.width, glow_rect.height),
            border_radius=BORDER_RADIUS_GLOW
        )
        surface.blit(glow_surface, glow_rect.topleft)
    
    # Path-colored block behind Ash to match path color without covering sprite
    block_rect = player_rect.inflate(10, 10)
    pygame.draw.rect(surface, game.color_scheme['path'], block_rect, border_radius=6)
    
    # Draw player sprite with preserved aspect ratio (no frame)
    if game.player_sprite:
        sprite = game.player_sprite
        sw, sh = sprite.get_size()
        if sw == 0 or sh == 0:
            scaled = sprite
        else:
            scale = min(player_rect.width / sw, player_rect.height / sh)
            new_size = (max(1, int(sw * scale)), max(1, int(sh * scale)))
            scaled = pygame.transform.smoothscale(sprite, new_size)
        dst = scaled.get_rect(center=player_rect.center)
        surface.blit(scaled, dst.topleft)
    else:
        center = (player_rect.centerx, player_rect.centery)
        radius = player_size // 2
        pygame.draw.circle(surface, (60, 90, 140), center, radius)  # jacket
        pygame.draw.circle(surface, (230, 230, 240), center, int(radius * 0.75))  # face/inner
        pygame.draw.circle(surface, (200, 40, 40), (center[0], center[1] - radius // 3), int(radius * 0.8), width=3)  # cap brim hint
        pygame.draw.circle(surface, (20, 40, 70), center, radius, width=2)  # outline
    
    # Remove background highlight to avoid covering the sprite


def _draw_goal(surface: pygame.Surface, game: Game, offset_x: int, offset_y: int) -> None:
    """Draw the goal with optimized artistic pulsing effect."""
    goal_size = game.cell_size // 3
    pulse = math.sin(pygame.time.get_ticks() * PULSE_SPEED_GOAL) * PULSE_AMPLITUDE_GOAL
    goal_size += int(pulse)
    
    goal_rect = pygame.Rect(
        offset_x + game.goal_pos[0] * game.cell_size + (game.cell_size - goal_size) // 2,
        offset_y + game.goal_pos[1] * game.cell_size + (game.cell_size - goal_size) // 2,
        goal_size,
        goal_size
    )
    
    # Draw simple glow (optimized - single layer)
    if not game.win:
        glow_rect = goal_rect.inflate(GLOW_INFLATE, GLOW_INFLATE)
        glow_surface = pygame.Surface(
            (glow_rect.width, glow_rect.height),
            pygame.SRCALPHA
        )
        pygame.draw.rect(
            glow_surface,
            (*PURPLE, GLOW_ALPHA_GOAL),
            (0, 0, glow_rect.width, glow_rect.height),
            border_radius=BORDER_RADIUS_GLOW
        )
        surface.blit(glow_surface, glow_rect.topleft)
    
    # Draw goal as checkered flag; fall back to Ditto or Poké Ball
    center = (goal_rect.centerx, goal_rect.centery)
    radius = goal_size // 2
    if game.flag_surface:
        scaled = pygame.transform.smoothscale(game.flag_surface, (goal_size, goal_size))
        surface.blit(scaled, goal_rect.topleft)
    elif game.ditto_surface:
        scaled = pygame.transform.smoothscale(game.ditto_surface, (goal_size, goal_size))
        surface.blit(scaled, goal_rect.topleft)
    else:
        # Ball base
        pygame.draw.circle(surface, (235, 30, 40), center, radius)
        pygame.draw.circle(surface, (255, 255, 255), center, radius, width=0)
        pygame.draw.rect(surface, (255, 255, 255), (center[0] - radius, center[1], radius * 2, radius))
        # Shading
        highlight_rect = pygame.Rect(center[0] - radius, center[1] - radius, radius * 2, radius)
        pygame.draw.ellipse(surface, (255, 120, 120), highlight_rect)
        # Outline and band
        pygame.draw.circle(surface, (10, 10, 10), center, radius, width=2)
        pygame.draw.line(surface, (10, 10, 10), (center[0] - radius, center[1]), (center[0] + radius, center[1]), 3)
        # Center button
        pygame.draw.circle(surface, (10, 10, 10), center, radius // 2)
        pygame.draw.circle(surface, (255, 255, 255), center, max(3, radius // 2 - 3))
        pygame.draw.circle(surface, (180, 180, 180), center, max(2, radius // 2 - 6))
    
    # Draw goal highlight
    highlight_rect = goal_rect.inflate(HIGHLIGHT_INFLATE, HIGHLIGHT_INFLATE)
    pygame.draw.rect(
        surface,
        GOAL_HIGHLIGHT,
        highlight_rect,
        border_radius=BORDER_RADIUS_SMALL
    )


def _draw_ui(surface: pygame.Surface, game: Game, grid_height: int, screen_width: int) -> None:
    """Draw the UI elements (stats, instructions, messages)."""
    window_width = screen_width
    # Calculate where UI starts (after grid) - fixed at FIXED_WINDOW_HEIGHT for fixed window
    screen_height = surface.get_height()
    grid_area_height = FIXED_WINDOW_HEIGHT
    offset_y = (grid_area_height - grid_height) // 2
    ui_start_y = FIXED_WINDOW_HEIGHT
    
    # Draw UI background with gradient effect
    pygame.draw.rect(surface, UI_BG, (0, ui_start_y, window_width, UI_HEIGHT))
    
    # Draw decorative top border with gradient
    border_height = 3
    for i in range(border_height):
        alpha = 255 - (i * 80)
        border_color = (*UI_BORDER[:2], min(255, alpha))
        pygame.draw.line(
            surface,
            UI_BORDER,
            (0, ui_start_y + i),
            (window_width, ui_start_y + i),
            1
        )
    
    # Create bold font for headers (used in stats and instructions)
    bold_small_font = pygame.font.SysFont(FONT_NAME, FONT_SIZE_SMALL, bold=True)
    
    # Draw game stats with difficulty indicator
    difficulty = "⭐" * min(5, game.level) + "☆" * max(0, 5 - min(5, game.level))
    
    # Format time remaining (MM:SS format, no 's')
    time_minutes = int(game.time_remaining // 60)
    time_seconds = int(game.time_remaining % 60)
    # Enhanced color coding
    if game.time_remaining < 15:
        time_color = UI_ACCENT_RED
    elif game.time_remaining < 30:
        time_color = UI_ACCENT_ORANGE
    else:
        time_color = UI_ACCENT_BLUE
    time_str = f"{time_minutes:02d}:{time_seconds:02d}"
    
    # Format moves remaining
    moves_remaining = max(0, game.max_moves - game.moves)
    # Enhanced color coding
    if moves_remaining < 8:
        moves_color = UI_ACCENT_RED
    elif moves_remaining < 15:
        moves_color = UI_ACCENT_ORANGE
    else:
        moves_color = UI_ACCENT_BLUE
    
    # Draw stats in a horizontal card-like container
    card_x = UI_TEXT_OFFSET_X
    card_y = ui_start_y + UI_TEXT_OFFSET_Y
    card_width = window_width - UI_TEXT_OFFSET_X * 2 - 220  # Full width minus instructions card
    card_height = 110  # Increased height to fit stars and prevent overlap
    
    # Card shadow
    shadow_offset = 2
    shadow_rect = pygame.Rect(
        card_x + shadow_offset,
        card_y + shadow_offset,
        card_width,
        card_height
    )
    shadow_surface = pygame.Surface((card_width, card_height), pygame.SRCALPHA)
    pygame.draw.rect(shadow_surface, (*UI_SHADOW, 30), (0, 0, card_width, card_height), border_radius=8)
    surface.blit(shadow_surface, shadow_rect.topleft)
    
    # Card background
    card_rect = pygame.Rect(card_x, card_y, card_width, card_height)
    pygame.draw.rect(surface, UI_CARD_BG, card_rect, border_radius=8)
    pygame.draw.rect(surface, UI_BORDER, card_rect, width=1, border_radius=8)
    
    # Stats content with horizontal spacing - evenly distributed with proper padding
    stats_y = card_y + 12
    available_width = card_width - 60  # More padding to prevent edge issues
    num_stats = 5  # LEVEL, TIME, MOVES, SCORE, BEST
    stat_section_width = available_width // num_stats
    stat_x_start = card_x + 30
    
    # Level section
    level_x = stat_x_start
    level_header = small_font.render("LEVEL", True, UI_TEXT_SECONDARY)
    surface.blit(level_header, (level_x, stats_y))
    level_value = bold_small_font.render(f"{game.level}/{MAX_LEVEL}", True, UI_ACCENT_BLUE)
    surface.blit(level_value, (level_x, stats_y + 18))
    # Difficulty stars below level value
    difficulty = "⭐" * min(5, game.level) + "☆" * max(0, 5 - min(5, game.level))
    diff_text = small_font.render(difficulty, True, GOLD)
    surface.blit(diff_text, (level_x, stats_y + 36))
    
    # Time remaining section
    time_x = level_x + stat_section_width
    time_label = small_font.render("TIME", True, UI_TEXT_SECONDARY)
    surface.blit(time_label, (time_x, stats_y))
    time_text = medium_font.render(time_str, True, time_color)
    surface.blit(time_text, (time_x, stats_y + 18))
    # Compact progress bar under the timer
    bar_width = max(48, stat_section_width - 16)
    bar_height = 6
    bar_x = time_x
    bar_y = stats_y + 42
    time_ratio = 0.0 if game.time_limit <= 0 else max(0.0, min(1.0, game.time_remaining / game.time_limit))
    pygame.draw.rect(surface, UI_BORDER, (bar_x, bar_y, bar_width, bar_height), border_radius=3)
    fill_width = max(0, int(bar_width * time_ratio))
    if fill_width > 0:
        pygame.draw.rect(surface, time_color, (bar_x, bar_y, fill_width, bar_height), border_radius=3)
    
    # Moves section - ensure "left" text doesn't overlap
    moves_x = time_x + stat_section_width
    moves_label = small_font.render("MOVES", True, UI_TEXT_SECONDARY)
    surface.blit(moves_label, (moves_x, stats_y))
    moves_text = medium_font.render(f"{game.moves}/{game.max_moves}", True, moves_color)
    surface.blit(moves_text, (moves_x, stats_y + 18))
    moves_remaining_text = small_font.render(f"{moves_remaining} left", True, moves_color)
    surface.blit(moves_remaining_text, (moves_x, stats_y + 36))
    
    # Score section - positioned to avoid overlap with "left" text
    score_x = moves_x + stat_section_width
    score_label = small_font.render("SCORE", True, UI_TEXT_SECONDARY)
    surface.blit(score_label, (score_x, stats_y))
    score_text = medium_font.render(str(game.score), True, UI_ACCENT_BLUE)
    surface.blit(score_text, (score_x, stats_y + 18))
    
    # Best Score section
    best_x = score_x + stat_section_width
    best_label = small_font.render("BEST", True, UI_TEXT_SECONDARY)
    surface.blit(best_label, (best_x, stats_y))
    best_value = str(game.best_score) if game.best_score > 0 else "--"
    best_text = medium_font.render(best_value, True, GOLD if game.best_score > 0 else UI_TEXT_SECONDARY)
    surface.blit(best_text, (best_x, stats_y + 18))
    
    # Badges section (Pokémon types collected)
    badges_x = best_x + stat_section_width
    badges_label = small_font.render("BADGES", True, UI_TEXT_SECONDARY)
    surface.blit(badges_label, (badges_x, stats_y))
    badges_display = ", ".join(sorted(b.title() for b in game.type_badges)) if game.type_badges else "None"
    badges_text = small_font.render(badges_display[:14] + ("..." if len(badges_display) > 14 else ""), True, UI_TEXT_PRIMARY)
    surface.blit(badges_text, (badges_x, stats_y + 18))
    
    # Draw instructions in a horizontal card on the right
    instructions_card_x = window_width - 220
    instructions_card_y = ui_start_y + UI_TEXT_OFFSET_Y
    instructions_card_width = 200
    instructions_card_height = 110  # Match stats card height
    
    # Card shadow
    instructions_shadow_rect = pygame.Rect(
        instructions_card_x + shadow_offset,
        instructions_card_y + shadow_offset,
        instructions_card_width,
        instructions_card_height
    )
    instructions_shadow_surface = pygame.Surface((instructions_card_width, instructions_card_height), pygame.SRCALPHA)
    pygame.draw.rect(instructions_shadow_surface, (*UI_SHADOW, 30), (0, 0, instructions_card_width, instructions_card_height), border_radius=8)
    surface.blit(instructions_shadow_surface, instructions_shadow_rect.topleft)
    
    # Card background
    instructions_card_rect = pygame.Rect(instructions_card_x, instructions_card_y, instructions_card_width, instructions_card_height)
    pygame.draw.rect(surface, UI_CARD_BG, instructions_card_rect, border_radius=8)
    pygame.draw.rect(surface, UI_BORDER, instructions_card_rect, width=1, border_radius=8)
    
    # Instructions content - horizontal layout with proper spacing
    # Use smaller fonts specifically for guidelines
    guidelines_font_size = 10
    guidelines_bold_font = pygame.font.SysFont(FONT_NAME, guidelines_font_size, bold=True)
    guidelines_font = pygame.font.SysFont(FONT_NAME, guidelines_font_size)
    
    instructions_y = instructions_card_y + 12
    instructions_x_start = instructions_card_x + 16
    available_inst_width = instructions_card_width - 32  # More padding to prevent edge cutoff
    num_sections = 3  # CONTROLS, OBJECTIVE, LIMITS
    section_width = available_inst_width // num_sections
    
    # CONTROLS section
    controls_x = instructions_x_start
    controls_label = guidelines_bold_font.render("CONTROLS", True, UI_ACCENT_BLUE)
    surface.blit(controls_label, (controls_x, instructions_y))
    controls_text = guidelines_font.render("Arrows/WASD", True, UI_TEXT_PRIMARY)
    surface.blit(controls_text, (controls_x, instructions_y + 18))
    controls_text2 = guidelines_font.render("R: reset", True, UI_TEXT_PRIMARY)
    surface.blit(controls_text2, (controls_x, instructions_y + 34))
    controls_text3 = guidelines_font.render("P/Space: pause", True, UI_TEXT_PRIMARY)
    surface.blit(controls_text3, (controls_x, instructions_y + 50))
    
    # OBJECTIVE section
    objective_x = controls_x + section_width
    objective_label = guidelines_bold_font.render("OBJECTIVE", True, UI_ACCENT_BLUE)
    surface.blit(objective_label, (objective_x, instructions_y))
    objective_text1 = guidelines_font.render("Reach goal", True, UI_TEXT_PRIMARY)
    surface.blit(objective_text1, (objective_x, instructions_y + 18))
    objective_text2 = guidelines_font.render("Avoid type tiles", True, UI_TEXT_PRIMARY)
    surface.blit(objective_text2, (objective_x, instructions_y + 36))
    
    # LIMITS section - ensure text doesn't go to edge
    limits_x = objective_x + section_width
    limits_label = guidelines_bold_font.render("LIMITS", True, UI_ACCENT_BLUE)
    surface.blit(limits_label, (limits_x, instructions_y))
    limits_text1 = guidelines_font.render(f"Time: {int(game.time_limit)}s", True, UI_TEXT_PRIMARY)
    surface.blit(limits_text1, (limits_x, instructions_y + 18))
    limits_text2 = guidelines_font.render(f"Moves: {game.max_moves}", True, UI_TEXT_PRIMARY)
    surface.blit(limits_text2, (limits_x, instructions_y + 36))
    limits_text3 = guidelines_font.render("Poké Balls: bonus", True, UI_TEXT_PRIMARY)
    surface.blit(limits_text3, (limits_x, instructions_y + 54))
    
    # Draw message if any - enhanced styling
    if game.message:
        # Determine message color and style
        is_lose = "lose" in game.message.lower() or "you lose" in game.message.lower()
        is_win = "complete" in game.message.lower() or "win" in game.message.lower()
        
        if is_lose:
            msg_color = UI_ACCENT_RED
            msg_bg_color = (255, 240, 240)  # Light red background
            msg_size = FONT_SIZE_LARGE + 6  # Even larger for lose messages
        elif is_win:
            msg_color = UI_ACCENT_GREEN
            msg_bg_color = (240, 255, 240)  # Light green background
            msg_size = FONT_SIZE_LARGE + 2
        else:
            msg_color = UI_ACCENT_BLUE
            msg_bg_color = (240, 245, 255)  # Light blue background
            msg_size = FONT_SIZE_LARGE
        
        # Create message font
        message_font = pygame.font.SysFont(FONT_NAME, msg_size, bold=True)
        text_surface = message_font.render(game.message, True, msg_color)
        text_rect = text_surface.get_rect(
            center=(window_width // 2, ui_start_y + MESSAGE_CENTER_Y_OFFSET)
        )
        
        # Draw enhanced background for message
        if is_lose or is_win:
            bg_padding = 25
            bg_rect = text_rect.inflate(bg_padding * 2, bg_padding)
            
            # Shadow
            shadow_rect = bg_rect.move(shadow_offset, shadow_offset)
            shadow_surface = pygame.Surface((shadow_rect.width, shadow_rect.height), pygame.SRCALPHA)
            pygame.draw.rect(shadow_surface, (*UI_SHADOW, 40), (0, 0, shadow_rect.width, shadow_rect.height), border_radius=12)
            surface.blit(shadow_surface, shadow_rect.topleft)
            
            # Main background with rounded corners
            bg_surface = pygame.Surface((bg_rect.width, bg_rect.height), pygame.SRCALPHA)
            pygame.draw.rect(bg_surface, (*msg_bg_color, 250), (0, 0, bg_rect.width, bg_rect.height), border_radius=12)
            pygame.draw.rect(bg_surface, (*msg_color, 255), (0, 0, bg_rect.width, bg_rect.height), width=3, border_radius=12)
            surface.blit(bg_surface, bg_rect.topleft)
        
        surface.blit(text_surface, text_rect)
    
    # Encounter popup
    if game.encounter_timer > 0 and game.encounter_text:
        encounter_font = pygame.font.SysFont(FONT_NAME, FONT_SIZE_SMALL, bold=True)
        encounter_surface = encounter_font.render(game.encounter_text, True, UI_ACCENT_RED)
        enc_rect = encounter_surface.get_rect(center=(window_width // 2, ui_start_y + UI_HEIGHT - 25))
        bg_rect = enc_rect.inflate(16, 8)
        pygame.draw.rect(surface, (255, 245, 235), bg_rect, border_radius=8)
        pygame.draw.rect(surface, UI_ACCENT_RED, bg_rect, width=2, border_radius=8)
        surface.blit(encounter_surface, enc_rect)
    
    # Draw restart hint if game over and won
    if game.game_over and game.win:
        restart_text = small_font.render("Press R to restart", True, GRAY)
        restart_rect = restart_text.get_rect(
            center=(window_width // 2, ui_start_y + RESTART_HINT_Y_OFFSET)
        )
        surface.blit(restart_text, restart_rect)

    # Pause overlay across the playfield
    if game.paused:
        overlay = pygame.Surface((window_width, FIXED_WINDOW_HEIGHT), pygame.SRCALPHA)
        overlay.fill((20, 24, 32, 140))
        surface.blit(overlay, (0, 0))
        pause_font = pygame.font.SysFont(FONT_NAME, 36, bold=True)
        pause_label = pause_font.render("PAUSED", True, WHITE)
        pause_rect = pause_label.get_rect(center=(window_width // 2, FIXED_WINDOW_HEIGHT // 2 - 12))
        surface.blit(pause_label, pause_rect)
        hint_font = pygame.font.SysFont(FONT_NAME, FONT_SIZE_MEDIUM)
        hint = hint_font.render("Press P or Space to resume", True, UI_BORDER)
        hint_rect = hint.get_rect(center=(window_width // 2, FIXED_WINDOW_HEIGHT // 2 + 24))
        surface.blit(hint, hint_rect)


# ============================================================================
# MAIN FUNCTION
# ============================================================================

def main() -> None:
    """Main game loop."""
    pygame.init()
    clock = pygame.time.Clock()
    current_level = 1
    
    # Initialize fixed window size
    screen_width = FIXED_WINDOW_WIDTH
    screen_height = FIXED_WINDOW_HEIGHT + UI_HEIGHT
    screen = pygame.display.set_mode((screen_width, screen_height))
    pygame.display.set_caption(f"Chromapath - Level {current_level}")
    
    # Set window icon
    try:
        icon = pygame.Surface((ICON_SIZE, ICON_SIZE))
        icon.fill(BLUE)
        pygame.display.set_icon(icon)
    except (pygame.error, AttributeError):
        # Silently fail for icon setting errors (non-critical)
        pass
    
    # Calculate available grid area (fixed window height for grid)
    grid_area_height = FIXED_WINDOW_HEIGHT
    grid_area_width = screen_width
    
    # Create game and calculate cell size based on screen dimensions
    game = Game(current_level)
    game.cell_size = calculate_cell_size(game.grid_size, grid_area_width, grid_area_height)
    
    running = True
    
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:  # Exit fullscreen
                    running = False
                elif event.key == pygame.K_r:  # Reset game
                    current_best = game.best_score  # Preserve best score
                    game = Game(game.level)
                    # Recalculate cell size
                    grid_area_height = FIXED_WINDOW_HEIGHT
                    game.cell_size = calculate_cell_size(game.grid_size, screen_width, grid_area_height)
                    game.best_score = current_best
                elif event.key in (pygame.K_p, pygame.K_SPACE):
                    game.toggle_pause()
                elif not game.game_over and not game.paused:
                    # Handle movement (arrow keys + WASD)
                    movement_map = {
                        pygame.K_UP: (0, -1),
                        pygame.K_DOWN: (0, 1),
                        pygame.K_LEFT: (-1, 0),
                        pygame.K_RIGHT: (1, 0),
                        pygame.K_w: (0, -1),
                        pygame.K_s: (0, 1),
                        pygame.K_a: (-1, 0),
                        pygame.K_d: (1, 0),
                    }
                    if event.key in movement_map:
                        game.move_player(*movement_map[event.key])
        
        # Update game state
        game.update()
        
        # Handle game over - restart from level 1
        if not game.paused and game.should_restart and game.message_timer == 0:
            current_best = game.best_score  # Preserve best score
            current_level = 1  # Restart from level 1
            pygame.display.set_caption(f"Chromapath - Level {current_level}")
            game = Game(current_level)
            # Recalculate cell size
            grid_area_height = FIXED_WINDOW_HEIGHT
            game.cell_size = calculate_cell_size(game.grid_size, screen_width, grid_area_height)
            game.best_score = current_best
            game.should_restart = False
        
        # Handle level completion
        if not game.paused and game.win and game.message_timer == 0 and not game.game_over:
            current_best = game.best_score  # Preserve best score
            current_level = game.level + 1
            
            if current_level <= MAX_LEVEL:
                # Create new game with next level
                pygame.display.set_caption(f"Chromapath - Level {current_level}")
                game = Game(current_level)
                # Recalculate cell size for new level
                grid_area_height = FIXED_WINDOW_HEIGHT
                game.cell_size = calculate_cell_size(game.grid_size, screen_width, grid_area_height)
                game.best_score = current_best  # Carry over best score
            else:
                # Game completed
                game.show_message("Congratulations! You've completed all levels and won a prize!")
                game.game_over = True
        
        # Draw everything
        screen.fill(WHITE)
        draw_grid(screen, game, screen_width, screen_height)
        pygame.display.flip()
        
        # Cap the frame rate
        clock.tick(FPS)
    
    # Clean up sound
    try:
        game.sound_manager.stop_music()
        pygame.mixer.quit()
    except (pygame.error, AttributeError):
        # Silently fail for cleanup errors (non-critical)
        pass
    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
