import pygame
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.settings import *
from src.core.grid import make_grid, draw_grid, deep_copy_grid
from src.algorithms.search import algorithm_astar, algorithm_dijkstra
from src.algorithms.maze import recursive_division
from src.ui import Button

# --- GLOBAL STATE ---
CURRENT_WIDTH = WIDTH
CURRENT_HEIGHT = HEIGHT
DYNAMIC_NODE_SIZE = NODE_SIZE 

# --- HELPERS ---
def calculate_optimal_node_size(window_width, window_height, is_comparing=False):
    available_height = window_height - (TOOLBAR_HEIGHT + HEADER_HEIGHT + 30)
    if is_comparing:
        available_width = (window_width - 60) // 2 
    else:
        available_width = window_width - 40

    size_by_h = available_height // ROWS
    size_by_w = available_width // ROWS
    return max(10, min(size_by_h, size_by_w))

def resize_grid_coordinates(grid, new_size):
    for i, row in enumerate(grid):
        for j, node in enumerate(row):
            node.size = new_size
            node.x = i * new_size
            node.y = j * new_size

def get_grid_dimensions():
    return ROWS * DYNAMIC_NODE_SIZE

def get_layout_positions(width, is_comparing=False):
    grid_px = get_grid_dimensions()
    if not is_comparing:
        single_x = (width - grid_px) // 2
        return single_x, 0, 0
    else:
        gap = (width - (grid_px * 2)) // 3
        left_x = gap
        right_x = gap * 2 + grid_px
        return 0, left_x, right_x

def create_buttons(width):
    btn_y = 20
    center = width // 2
    return [
        Button(center - 320, btn_y, 80, 35, "Maze", "GEN_MAZE"),
        Button(center - 220, btn_y, 80, 35, "Reset", "RESET"),
        Button(center - 120, btn_y, 110, 35, "Dijkstra", "RUN_DIJKSTRA"),
        Button(center + 10, btn_y, 80, 35, "A*", "RUN_ASTAR"),
        Button(center + 110, btn_y, 130, 35, "Compare", "COMPARE")
    ]

def get_clicked_pos(pos, offset_x, offset_y):
    mouse_x, mouse_y = pos
    if mouse_y < offset_y: return None
    rel_x = mouse_x - offset_x
    rel_y = mouse_y - offset_y
    row = rel_x // DYNAMIC_NODE_SIZE
    col = rel_y // DYNAMIC_NODE_SIZE
    if 0 <= row < ROWS and 0 <= col < ROWS:
        return row, col
    return None

def count_path_nodes(grid):
    count = 0
    for row in grid:
        for node in row:
            if node.color == PATH: count += 1
    return count

def draw_legend(win, width, y_pos):
    font = pygame.font.SysFont('Segoe UI', 14)
    items = [
        ("Start", START_COLOR), 
        ("End", END_COLOR), 
        ("Wall", BARRIER), 
        ("Mud (10x)", WEIGHT_COLOR),
        ("Smooth", (50, 255, 50)) 
    ]
    total_width = len(items) * 110
    start_x = (width - total_width) // 2
    for text, color in items:
        # For 'Smooth', draw a line instead of a box
        if text == "Smooth":
             pygame.draw.line(win, color, (start_x, y_pos + 7), (start_x + 15, y_pos + 7), 3)
        else:
            pygame.draw.rect(win, color, (start_x, y_pos, 15, 15), border_radius=3)
        
        label = font.render(text, True, TEXT_COLOR)
        win.blit(label, (start_x + 20, y_pos - 2))
        start_x += 110

def draw_smooth_path(win, waypoints, offset_x, offset_y, node_size):
    """Draws the CNC smoothed path over the grid."""
    if len(waypoints) < 2: return
    
    # Convert grid coordinates to pixel coordinates (center of node)
    points = []
    half = node_size // 2
    for node in waypoints:
        px = node.x + offset_x + half
        py = node.y + offset_y + half
        points.append((px, py))
        
    # Draw Lines
    pygame.draw.lines(win, (50, 255, 50), False, points, 4)
    
    # Draw Waypoints (Joints)
    for p in points:
        pygame.draw.circle(win, (255, 255, 255), p, 4)

# --- MAIN ---
def main():
    global CURRENT_WIDTH, CURRENT_HEIGHT, DYNAMIC_NODE_SIZE
    
    pygame.init()
    WIN = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)
    pygame.display.set_caption("Pathfinding Visualizer Pro")
    clock = pygame.time.Clock()

    DYNAMIC_NODE_SIZE = calculate_optimal_node_size(WIDTH, HEIGHT)
    GRID_PX = get_grid_dimensions()
    GRID_Y_OFFSET = TOOLBAR_HEIGHT + HEADER_HEIGHT + 10
    SINGLE_X, LEFT_X, RIGHT_X = get_layout_positions(WIDTH, False)

    main_grid = make_grid(ROWS, WIDTH)
    resize_grid_coordinates(main_grid, DYNAMIC_NODE_SIZE)

    start_node = None
    end_node = None
    
    buttons = create_buttons(WIDTH)
    active_simulations = [] 
    mode = "EDIT"

    run = True
    while run:
        clock.tick(FPS)
        WIN.fill(BG_COLOR)
        
        # 1. UI
        pygame.draw.rect(WIN, TOOLBAR_COLOR, (0, 0, CURRENT_WIDTH, TOOLBAR_HEIGHT))
        for btn in buttons: btn.draw(WIN)
        draw_legend(WIN, CURRENT_WIDTH, 70) 

        # 2. DRAW GRIDS & HEADERS
        def draw_header(lines, x_center):
            font = pygame.font.SysFont('Segoe UI', 16, bold=True)
            y = TOOLBAR_HEIGHT + 5
            for line in lines:
                label = font.render(line, True, TEXT_COLOR)
                rect = label.get_rect(center=(x_center, y))
                WIN.blit(label, rect)
                y += 20

        # Helper to format stats
        def get_stats_text(sim):
            if not sim['done']: return [sim['name']]
            return [
                f"{sim['name']} | Visited: {sim['metrics'].get('visited', 0)}",
                f"Time: {sim['metrics'].get('time', 0):.2f}ms | Path: {sim['path_len']}"
            ]

        if mode == "EDIT" or mode == "RUN_SINGLE" or mode == "GENERATING_MAZE":
            SINGLE_X, _, _ = get_layout_positions(CURRENT_WIDTH, False)
            
            if mode == "RUN_SINGLE" and active_simulations:
                sim = active_simulations[0]
                draw_header(get_stats_text(sim), CURRENT_WIDTH // 2)
                draw_grid(WIN, sim['grid'], offset_x=SINGLE_X, offset_y=GRID_Y_OFFSET)
                
                # DRAW SMOOTH PATH
                if sim['done'] and 'smooth_path' in sim['metrics']:
                    draw_smooth_path(WIN, sim['metrics']['smooth_path'], SINGLE_X, GRID_Y_OFFSET, DYNAMIC_NODE_SIZE)
            else:
                status = "Generating Maze..." if mode == "GENERATING_MAZE" else "Draw Walls (Drag) or Mud (Shift+Drag)"
                draw_header([status], CURRENT_WIDTH // 2)
                draw_grid(WIN, main_grid, offset_x=SINGLE_X, offset_y=GRID_Y_OFFSET)

            GRID_PX = get_grid_dimensions()
            pygame.draw.rect(WIN, (60, 60, 60), (SINGLE_X - 2, GRID_Y_OFFSET - 2, GRID_PX + 4, GRID_PX + 4), 2)

        elif mode == "RUN_COMPARE":
            _, LEFT_X, RIGHT_X = get_layout_positions(CURRENT_WIDTH, True)
            for sim in active_simulations:
                draw_grid(WIN, sim['grid'], offset_x=sim['offset'], offset_y=GRID_Y_OFFSET)
                draw_header(get_stats_text(sim), sim['offset'] + GRID_PX // 2)
                
                if sim['done'] and 'smooth_path' in sim['metrics']:
                    draw_smooth_path(WIN, sim['metrics']['smooth_path'], sim['offset'], GRID_Y_OFFSET, DYNAMIC_NODE_SIZE)

        # 3. LOGIC STEPS
        if mode != "EDIT":
            for sim in active_simulations:
                if not sim['done']:
                    try:
                        # Generator yields True until finished, then returns metrics dict
                        result = next(sim['generator'])
                    except StopIteration as e:
                        sim['done'] = True
                        if mode == "GENERATING_MAZE":
                            mode = "EDIT"
                            active_simulations = [] 
                        else:
                            # Capture the return value from the generator (Metrics)
                            sim['metrics'] = e.value
                            sim['path_len'] = count_path_nodes(sim['grid'])

        # 4. EVENTS
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                run = False

            if event.type == pygame.VIDEORESIZE:
                CURRENT_WIDTH, CURRENT_HEIGHT = event.w, event.h
                WIN = pygame.display.set_mode((CURRENT_WIDTH, CURRENT_HEIGHT), pygame.RESIZABLE)
                
                is_comparing = (mode == "RUN_COMPARE")
                DYNAMIC_NODE_SIZE = calculate_optimal_node_size(CURRENT_WIDTH, CURRENT_HEIGHT, is_comparing)
                resize_grid_coordinates(main_grid, DYNAMIC_NODE_SIZE)
                for sim in active_simulations: resize_grid_coordinates(sim['grid'], DYNAMIC_NODE_SIZE)
                
                SINGLE_X, LEFT_X, RIGHT_X = get_layout_positions(CURRENT_WIDTH, is_comparing)
                buttons = create_buttons(CURRENT_WIDTH)
                
                if is_comparing and len(active_simulations) >= 2:
                    active_simulations[0]['offset'] = LEFT_X
                    active_simulations[1]['offset'] = RIGHT_X
                elif active_simulations:
                    active_simulations[0]['offset'] = SINGLE_X

            if event.type == pygame.MOUSEBUTTONDOWN:
                click_pos = pygame.mouse.get_pos()
                clicked_btn = False
                for btn in buttons:
                    if btn.is_clicked(click_pos):
                        clicked_btn = True
                        
                        if btn.action_code == "RESET":
                            main_grid = make_grid(ROWS, WIDTH)
                            resize_grid_coordinates(main_grid, DYNAMIC_NODE_SIZE)
                            start_node = None; end_node = None; mode = "EDIT"; active_simulations = []
                        
                        elif btn.action_code == "GEN_MAZE" and mode == "EDIT":
                            main_grid = make_grid(ROWS, WIDTH)
                            resize_grid_coordinates(main_grid, DYNAMIC_NODE_SIZE)
                            start_node = None; end_node = None
                            mode = "GENERATING_MAZE"
                            maze_gen = recursive_division(main_grid, 0, 0, ROWS, ROWS)
                            active_simulations = [{
                                'generator': maze_gen, 'grid': main_grid, 
                                'offset': SINGLE_X, 'name': "Maze", 'done': False, 'path_len': 0
                            }]

                        elif (not start_node or not end_node) and btn.action_code not in ["RESET", "GEN_MAZE"]:
                            print("Add start/end first.")

                        elif btn.action_code == "RUN_ASTAR" and mode == "EDIT":
                            mode = "RUN_SINGLE"
                            g, s, e = deep_copy_grid(main_grid)
                            active_simulations = [{
                                'generator': algorithm_astar(g, s, e), 
                                'grid': g, 'offset': SINGLE_X, 'name': "A* Search", 
                                'done': False, 'path_len': 0, 'metrics': {}
                            }]

                        elif btn.action_code == "RUN_DIJKSTRA" and mode == "EDIT":
                            mode = "RUN_SINGLE"
                            g, s, e = deep_copy_grid(main_grid)
                            active_simulations = [{
                                'generator': algorithm_dijkstra(g, s, e), 
                                'grid': g, 'offset': SINGLE_X, 'name': "Dijkstra", 
                                'done': False, 'path_len': 0, 'metrics': {}
                            }]

                        elif btn.action_code == "COMPARE" and mode == "EDIT":
                            mode = "RUN_COMPARE"
                            DYNAMIC_NODE_SIZE = calculate_optimal_node_size(CURRENT_WIDTH, CURRENT_HEIGHT, is_comparing=True)
                            g_d, s_d, e_d = deep_copy_grid(main_grid)
                            resize_grid_coordinates(g_d, DYNAMIC_NODE_SIZE)
                            g_a, s_a, e_a = deep_copy_grid(main_grid)
                            resize_grid_coordinates(g_a, DYNAMIC_NODE_SIZE)
                            _, LEFT_X, RIGHT_X = get_layout_positions(CURRENT_WIDTH, True)
                            
                            active_simulations = [
                                {'generator': algorithm_dijkstra(g_d, s_d, e_d), 'grid': g_d, 'offset': LEFT_X, 'name': "Dijkstra", 'done': False, 'path_len': 0, 'metrics': {}},
                                {'generator': algorithm_astar(g_a, s_a, e_a), 'grid': g_a, 'offset': RIGHT_X, 'name': "A*", 'done': False, 'path_len': 0, 'metrics': {}}
                            ]

        # 5. CONTINUOUS LOGIC 
        mouse_pos = pygame.mouse.get_pos()
        for btn in buttons: btn.check_hover(mouse_pos)

        if mode == "EDIT":
            if mouse_pos[1] > GRID_Y_OFFSET:
                res = get_clicked_pos(mouse_pos, SINGLE_X, GRID_Y_OFFSET)
                if res:
                    row, col = res
                    node = main_grid[row][col]
                    
                    if pygame.mouse.get_pressed()[0]: 
                        keys = pygame.key.get_pressed()
                        if keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]:
                            if node != start_node and node != end_node: node.make_weight()
                        else:
                            if not start_node and node != end_node:
                                start_node = node; start_node.make_start()
                            elif not end_node and node != start_node:
                                end_node = node; end_node.make_end()
                            elif node != end_node and node != start_node and not node.is_weight():
                                node.make_barrier()
                                
                    elif pygame.mouse.get_pressed()[2]: 
                        node.reset()
                        if node == start_node: start_node = None
                        if node == end_node: end_node = None

        pygame.display.update()

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()