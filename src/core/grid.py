import pygame
from src.settings import *
from src.core.node import Node

def make_grid(rows, width):
    grid = []
    gap = NODE_SIZE 
    for i in range(rows):
        grid.append([])
        for j in range(rows):
            node = Node(i, j, gap)
            grid[i].append(node)
    return grid

def draw_grid(win, grid, offset_x=0, offset_y=0):
    for row in grid:
        for node in row:
            node.draw(win, offset_x=offset_x, offset_y=offset_y)

def deep_copy_grid(grid):
    new_grid = make_grid(len(grid), 0)
    start_pos = None
    end_pos = None

    for i in range(len(grid)):
        for j in range(len(grid[0])):
            original = grid[i][j]
            clone = new_grid[i][j]
            
            if original.is_barrier(): clone.make_barrier()
            elif original.is_start(): 
                clone.make_start()
                start_pos = clone
            elif original.is_end(): 
                clone.make_end()
                end_pos = clone
            elif original.is_weight():
                clone.make_weight()
    
    for row in new_grid:
        for node in row:
            node.update_neighbors(new_grid)
            
    return new_grid, start_pos, end_pos