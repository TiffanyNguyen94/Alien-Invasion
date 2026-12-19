import sys
from time import sleep
from pathlib import Path

import pygame

from settings import Settings

from game_stats import GameStats

from scoreboard import Scoreboard

from button import Button

from ship import Ship

from bullet import Bullet

from alien import Alien

class AlienInvasion:
    """Overall class to manage game assets and behavior."""

    def __init__(self):
        """Initialize the game, and create game resources."""
        pygame.init()
        self.clock = pygame.time.Clock()
        self.settings = Settings()

        self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        self.settings.screen_width = self.screen.get_rect().width
        self.settings.screen_height = self.screen.get_rect().height

        # Load and resize background image.
        background_path = Path("images/star_map_bg2.png")
        self.background = pygame.image.load(background_path).convert()

        self.background = pygame.transform.scale(
            self.background,
            (self.settings.screen_width, self.settings.screen_height)
        )

        pygame.display.set_caption("Alien Invasion")

        # Create an instance to store game statistics,
        # and create a scoreboard.

        self.stats = GameStats(self)
        self.sb = Scoreboard(self)

        self.ship = Ship(self)
        self.bullets = pygame.sprite.Group()
        self.aliens = pygame.sprite.Group()
        
        self._create_fleet()
    

        # Set the background color.
        self.bg_color = self.settings.bg_color

        # Start Alien Invasion in an active state.
        self.game_active = True

        # Start Alien Invasion in an inactive state.
        self.game_active = False

        # Make the Play button.
        self.play_button = Button(self, "PLAY")

        # Load sound effects.
        self._load_sounds()



    def run_game(self):
        """Start the main loop for the game."""
        while True:
            self._check_events()

            if self.game_active:
                self.ship.update()
                self._update_bullets()
                self._update_aliens() 
                
            self._update_screen()
            self.clock.tick(60)
        
        

            # Redraw the screen during each pass through the loop.
            self.screen.fill(self.settings.bg_color)
            self.ship.blitme()

    def _load_sounds(self):
        """Load sound effects for the game."""
        sound_folder = Path(__file__).resolve().parent / "sounds"

        # Load laser sound.
        laser_sound_path = Path("sounds/laser.wav")
        self.laser_sound = pygame.mixer.Sound(laser_sound_path)
        self.laser_sound.set_volume(0.6)

        # Load explosion sound
        explosion_sound_path = Path("sounds/bad-explosion.wav")
        self.explosion_sound = pygame.mixer.Sound(explosion_sound_path)
        self.explosion_sound.set_volume(0.05)

        # Load button click sound
        button_click_sound_path = Path("sounds/button-sound.mp3")
        self.button_click_sound = pygame.mixer.Sound(button_click_sound_path)
        self.button_click_sound.set_volume(0.6)

        # Set up background and endgame music paths.
        self.music_path = Path("sounds/Swan_Lake.mp3")
        self.endgame_music_path = Path("sounds/Raindrop.mp3")

    def _check_events(self):
        """Respond to keypresses and mouse events."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                sys.exit()
            elif event.type == pygame.KEYDOWN:
                self._check_keydown_events(event)
            elif event.type == pygame.KEYUP:
                self._check_keyup_events(event)
            elif event.type == pygame.MOUSEBUTTONDOWN:
                mouse_pos = pygame.mouse.get_pos()
                self._check_play_button(mouse_pos)

    def _check_play_button(self, mouse_pos):
        """Start a new game when the player clicks Play."""
        button_clicked = self.play_button.rect.collidepoint(mouse_pos)
        if button_clicked and not self.game_active:

            # Play button click sound
            self.button_click_sound.play()

            # Start gameplay music.
            self._play_background_music()

            # Reset the game settings.
            self.settings.initialize_dynamic_settings()

            # Reset the game statistics.
            self.stats.reset_stats()
            self.sb.prep_score()
            self.sb.prep_level()
            self.sb.prep_ships()
            self.game_active = True

            # Hide the mouse cursor.
            pygame.mouse.set_visible(False)

            # Get rid of any remaining bullets and aliens.
            self.bullets.empty()
            self.aliens.empty()

            # Create a new fleed and center the ship.
            self._create_fleet()
            self.ship.center_ship()

    def _check_keydown_events(self, event):
        """Respond to keypresses."""
        if event.key == pygame.K_RIGHT:
            self.ship.moving_right = True
        elif event.key == pygame.K_LEFT:
            self.ship.moving_left = True
        elif event.key == pygame.K_q:
            sys.exit()
        elif event.key == pygame.K_SPACE:
            self._fire_bullet()

    def _check_keyup_events(self, event):
        """Respond to key releases."""
        if event.key == pygame.K_RIGHT:
            self.ship.moving_right = False
        elif event.key == pygame.K_LEFT:
            self.ship.moving_left = False

    def _fire_bullet(self):
        """Create a new bullet and add it to the bullets group."""
        if len(self.bullets) < self.settings.bullets_allowed:
            new_bullet = Bullet(self)
            self.bullets.add(new_bullet)
            self.laser_sound.play()

    def _play_background_music(self):
        """Play looping background music during gameplay."""
        pygame.mixer.music.load(self.music_path)
        pygame.mixer.music.set_volume(0.4)
        pygame.mixer.music.play(-1)


    def _play_endgame_music(self):
        """Play endgame music starting at two minutes."""
        pygame.mixer.music.load(self.endgame_music_path)
        pygame.mixer.music.set_volume(0.4)
        pygame.mixer.music.play(loops=-1, start=120.0)

    def _update_bullets(self):
        """Update the position of bullets and get rif of old bullets"""
        self.bullets.update()

        # Get rid of the bullets that have dissapeared.
        for bullet in self.bullets.copy():
            if bullet.rect.bottom <= 0:
                self.bullets.remove(bullet)

        self._check_bullet_alien_collisions()

    def _check_bullet_alien_collisions(self):
        """Respond to bullet-alien collisions."""
        #Remove any bullets and aliens that have collided.
        collisions = pygame.sprite.groupcollide(
            self.bullets, self.aliens, True, True)

        if collisions:
            for aliens in collisions.values():
                self.stats.score += self.settings.alien_points
            self.sb.prep_score()
            self.sb.check_high_score()
            self.explosion_sound.play()

        if not self.aliens:
            # Destroy existing bullets and create new fleet
            self.bullets.empty()
            self._create_fleet()
            self.settings.increase_speed()

            # Reset fleet direction so new aliens face and move right.
            self.settings.fleet_direction = 1

            # Increase level.
            self.stats.level += 1
            self.sb.prep_level()

    def _update_aliens(self):
        """"Check if the fleet is at an edge, then update positions."""
        self._check_fleet_edges()
        self.aliens.update()

        # Look for alien-ship collisions.
        if pygame.sprite.spritecollideany(self.ship, self.aliens):
            self._ship_hit()

        # Look for aliens hitting the bottom of the screen.
        self._check_aliens_bottom()

    def _check_aliens_bottom(self):
        """Check if any aliens have reached the bottom of the screen."""
        for alien in self.aliens.sprites():
            if alien.rect.bottom >= self.settings.screen_height:
                # Treat this the same as if the ship got hit.
                self._ship_hit()
                break

    def _ship_hit(self):
        """Respond to the ship being hit by an alien."""

        # Play explosion sound when ship is hit.
        self.explosion_sound.play()
        
        if self.stats.ships_left > 0:
            # Decrement ships_left, and update scoreboard.
            self.stats.ships_left -= 1
            self.sb.prep_ships()

            # Get rid of any remaining bullets and aliens.
            self.bullets.empty()
            self.aliens.empty()

            # Reset fleet direction so aliens face and move right.
            self.settings.fleet_direction = 1

            # Create a new fleet and center the ship.
            self._create_fleet()
            self.ship.center_ship()

            # Pause.
            sleep(0.5)

        else:
            self.game_active = False
            pygame.mouse.set_visible(True)

            # Switch to endgame music.
            self._play_endgame_music()

    def _create_fleet(self):
        """Create a filled triangular foramtion of aliens."""
        alien = Alien(self)
        alien_width, alien_height = alien.rect.size

        center_x = self.settings.screen_width / 2
        top_y = alien_height
        rows = 6

        horizontal_spacing = alien_width + 20
        vertical_spacing = alien_height + 15

        for row in range(rows):
            aliens_in_row = row + 1
            y = top_y + row * vertical_spacing

            # Center each row horizontally on the screen.
            row_width = aliens_in_row * alien_width + (aliens_in_row - 1) * 10
            start_x = center_x - row_width / 2

            for col in range(aliens_in_row):
                x = start_x + col * horizontal_spacing
                self._create_alien(x, y)



    def _create_alien(self, x_position, y_position):
        """Create an alien and place it in the fleet."""
        new_alien = Alien(self)
        new_alien.x = x_position
        new_alien.rect.x = x_position
        new_alien.rect.y = y_position
        self.aliens.add(new_alien)

    def _check_fleet_edges(self):
        """Respond appropriately if any aliens have reached an edge."""
        for alien in self.aliens.sprites():
            if alien.check_edges():
                self._change_fleet_direction()
                break

    def _change_fleet_direction(self):
        """Drop the fleet, reverse direction, and flip alien images."""
        for alien in self.aliens.sprites():
            alien.rect.y += self.settings.fleet_drop_speed
            alien.flip_image()
        self.settings.fleet_direction *= -1



    def _update_screen(self):
        """Update images on the screen, and flip to the new screen."""
        self.screen.blit(self.background, (0, 0))
        for bullet in self.bullets.sprites():
            bullet.draw_bullet()
        self.ship.blitme()
        self.aliens.draw(self.screen)

        # Draw the score information.
        self.sb.show_score()

        # Draw the play button if the game is inactive.
        if not self.game_active:
            self.play_button.draw_button()

        pygame.display.flip()

if __name__ == '__main__':
    # Make a game instance, and run the game.
    ai = AlienInvasion()
    ai.run_game()

