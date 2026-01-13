import pygame
from src.settings import *

class Button:
    def __init__(self, x, y, width, height, text, action_code):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.action_code = action_code
        self.font = pygame.font.SysFont('Segoe UI', 16, bold=True) 
        self.is_hovered = False

    def draw(self, win):
        # 1. Shadow (for depth)
        shadow_rect = pygame.Rect(self.rect.x + 2, self.rect.y + 3, self.rect.width, self.rect.height)
        pygame.draw.rect(win, (10, 10, 10), shadow_rect, border_radius=8)

        # 2. Main Body
        color = BTN_HOVER if self.is_hovered else BTN_DEFAULT
        pygame.draw.rect(win, color, self.rect, border_radius=8)

        # 3. Text
        text_surf = self.font.render(self.text, True, BTN_TEXT)
        text_rect = text_surf.get_rect(center=self.rect.center)
        win.blit(text_surf, text_rect)

    def check_hover(self, mouse_pos):
        self.is_hovered = self.rect.collidepoint(mouse_pos)
        if self.is_hovered:
            pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_HAND)
        
    def is_clicked(self, mouse_pos):
        return self.rect.collidepoint(mouse_pos)