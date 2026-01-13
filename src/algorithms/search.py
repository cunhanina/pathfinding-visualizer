import pygame
import math
import time
from queue import PriorityQueue

# --- EUCLIDEAN HEURISTIC ---
def h_score(p1, p2):
    x1, y1 = p1
    x2, y2 = p2
    # Euclidean distance for smoother diagonal pull
    return math.sqrt((x1 - x2)**2 + (y1 - y2)**2)

def reconstruct_path(came_from, current):
    path = []
    while current in came_from:
        path.append(current)
        current = came_from[current]
        if not current.is_start():
            current.make_path()
        yield 
    path.append(current) # Add start node
    path.reverse()
    return path # Return the list of nodes for smoothing

# --- PATH SMOOTHING ---
def is_line_clear(grid, p1, p2):
    """
    Checks if a straight line between p1 and p2 is clear of barriers.
    """
    x0, y0 = p1.row, p1.col
    x1, y1 = p2.row, p2.col
    
    dx = abs(x1 - x0)
    dy = abs(y1 - y0)
    x, y = x0, y0
    
    sx = -1 if x0 > x1 else 1
    sy = -1 if y0 > y1 else 1
    
    if dx > dy:
        err = dx / 2.0
        while x != x1:
            # Skip checking the exact start point to avoid self-collision issues
            if grid[x][y].is_barrier() and (x, y) != (x0, y0): 
                return False
            err -= dy
            if err < 0:
                y += sy
                err += dx
            x += sx
    else:
        err = dy / 2.0
        while y != y1:
            if grid[x][y].is_barrier() and (x, y) != (x0, y0): 
                return False
            err -= dx
            if err < 0:
                x += sx
                err += dy
            y += sy
            
    # Check the final point too
    if grid[x][y].is_barrier() and (x, y) != (x0, y0):
        return False
        
    return True

def get_smooth_path(grid, raw_path):
    """
    Optimizes path using Greedy String Pulling.
    """
    if not raw_path or len(raw_path) < 3:
        return raw_path # No smoothing needed for tiny paths
    
    waypoints = [raw_path[0]]
    current_idx = 0
    
    # Iterate through the path
    while current_idx < len(raw_path) - 1:
        # Look ahead as far as possible
        found_shortcut = False
        for i in range(len(raw_path) - 1, current_idx, -1):
            target = raw_path[i]
            # Check line of sight
            if is_line_clear(grid, waypoints[-1], target):
                waypoints.append(target)
                current_idx = i
                found_shortcut = True
                break
        
        # If no shortcut found, step forward
        if not found_shortcut:
            current_idx += 1
            waypoints.append(raw_path[current_idx])
            
    return waypoints

# --- ALGORITHMS ---
def algorithm_dijkstra(grid, start, end):
    # Metrics
    start_time = time.perf_counter()
    accumulated_time = 0
    nodes_visited = 0
    
    count = 0
    open_set = PriorityQueue()
    open_set.put((0, count, start))
    came_from = {}
    
    g_score = {node: float("inf") for row in grid for node in row}
    g_score[start] = 0
    open_set_hash = {start}

    while not open_set.empty():
        # --- TIMER PAUSE ---
        accumulated_time += time.perf_counter() - start_time
        
        # Allow UI events (Quit) inside loop
        for event in pygame.event.get():
            if event.type == pygame.QUIT: pygame.quit()

        current = open_set.get()[2]
        open_set_hash.remove(current)
        nodes_visited += 1

        if current == end:
            # Reconstruct and Return Path + Metrics
            path_list = yield from reconstruct_path(came_from, end)
            end.make_end()
            
            # Post-Process: Smooth Path
            smooth_path = get_smooth_path(grid, path_list)
            
            return {
                'time': accumulated_time * 1000, # ms
                'visited': nodes_visited,
                'smooth_path': smooth_path
            }

        for neighbor in current.neighbors:
            # --- DIAGONAL MATH ---
            # If coordinates change in both X and Y, it's diagonal (cost 1.414)
            is_diagonal = (current.row != neighbor.row) and (current.col != neighbor.col)
            move_cost = 1.414 if is_diagonal else 1.0
            
            # Weighted cost (Mud logic + Diagonal logic)
            added_cost = move_cost * neighbor.weight
            
            temp_g_score = g_score[current] + added_cost

            if temp_g_score < g_score[neighbor]:
                came_from[neighbor] = current
                g_score[neighbor] = temp_g_score
                if neighbor not in open_set_hash:
                    count += 1
                    open_set.put((g_score[neighbor], count, neighbor))
                    open_set_hash.add(neighbor)
                    neighbor.make_open()
        
        if current != start:
            current.make_closed()
        
        # --- TIMER RESUME ---
        yield True 
        start_time = time.perf_counter()

    return None

def algorithm_astar(grid, start, end):
    # Metrics
    start_time = time.perf_counter()
    accumulated_time = 0
    nodes_visited = 0
    
    count = 0
    open_set = PriorityQueue()
    open_set.put((0, count, start))
    came_from = {}
    
    g_score = {node: float("inf") for row in grid for node in row}
    g_score[start] = 0
    f_score = {node: float("inf") for row in grid for node in row}
    f_score[start] = h_score(start.get_pos(), end.get_pos())

    open_set_hash = {start}

    while not open_set.empty():
        accumulated_time += time.perf_counter() - start_time
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT: pygame.quit()

        current = open_set.get()[2]
        open_set_hash.remove(current)
        nodes_visited += 1

        if current == end:
            path_list = yield from reconstruct_path(came_from, end)
            end.make_end()
            
            smooth_path = get_smooth_path(grid, path_list)
            
            return {
                'time': accumulated_time * 1000, # ms
                'visited': nodes_visited,
                'smooth_path': smooth_path
            }

        for neighbor in current.neighbors:
            is_diagonal = (current.row != neighbor.row) and (current.col != neighbor.col)
            move_cost = 1.414 if is_diagonal else 1.0
            added_cost = move_cost * neighbor.weight
            
            temp_g_score = g_score[current] + added_cost

            if temp_g_score < g_score[neighbor]:
                came_from[neighbor] = current
                g_score[neighbor] = temp_g_score
                f_score[neighbor] = temp_g_score + h_score(neighbor.get_pos(), end.get_pos())
                
                if neighbor not in open_set_hash:
                    count += 1
                    open_set.put((f_score[neighbor], count, neighbor))
                    open_set_hash.add(neighbor)
                    neighbor.make_open()

        if current != start:
            current.make_closed()
            
        yield True
        start_time = time.perf_counter()

    return None