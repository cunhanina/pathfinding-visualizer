import pygame
from src.settings import *

class Node:
    def __init__(self, row, col, size):
        self.row = row
        self.col = col
        self.size = size
        self.x = row * size
        self.y = col * size
        self.color = EMPTY
        self.neighbors = []
        self.total_rows = ROWS
        self.weight = 1 

    def get_pos(self):
        return self.row, self.col

    # Checks
    def is_closed(self): return self.color == CLOSED
    def is_open(self): return self.color == OPEN
    def is_barrier(self): return self.color == BARRIER
    def is_start(self): return self.color == START_COLOR
    def is_end(self): return self.color == END_COLOR
    def is_weight(self): return self.color == WEIGHT_COLOR

    # Setters
    def reset(self): 
        self.color = EMPTY
        self.weight = 1

    def make_start(self): self.color = START_COLOR
    def make_closed(self): self.color = CLOSED
    def make_open(self): self.color = OPEN
    def make_barrier(self): 
        self.color = BARRIER
        self.weight = 1 
        
    def make_end(self): self.color = END_COLOR
    def make_path(self): self.color = PATH
    
    def make_weight(self):
        self.color = WEIGHT_COLOR
        self.weight = WEIGHT_COST

    def draw(self, win, offset_x=0, offset_y=0):
        rect_x = self.x + offset_x
        rect_y = self.y + offset_y
        
        if self.color != EMPTY:
            pygame.draw.rect(win, self.color, (rect_x, rect_y, self.size - 1, self.size - 1), border_radius=3)
        else:
            pygame.draw.rect(win, GRID_LINE_COLOR, (rect_x, rect_y, self.size, self.size), 1)

    def update_neighbors(self, grid):
        self.neighbors = []
        
        # Directions: (d_row, d_col)
        # Cardinals: (1,0), (-1,0), (0,1), (0,-1)
        # Diagonals: (1,1), (1,-1), (-1,1), (-1,-1)
        directions = [
            (1, 0), (-1, 0), (0, 1), (0, -1), # Straight
            (1, 1), (1, -1), (-1, 1), (-1, -1) # Diagonal
        ]

        for dr, dc in directions:
            r, c = self.row + dr, self.col + dc

            # Check bounds
            if 0 <= r < self.total_rows and 0 <= c < self.total_rows: # Assuming square grid rows=cols
                neighbor = grid[r][c]
                
                # Basic check: Not a barrier
                if not neighbor.is_barrier():
                    self.neighbors.append(neighbor)

    def __lt__(self, other):
        return False