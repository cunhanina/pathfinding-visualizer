import random

def recursive_division(grid, row, col, height, width):
    """
    Args:
        row, col: The top-left starting coordinate of the section.
        height, width: The size of the section to divide.
    """
    # Base case: If the section is too small, stop
    if height <= 2 or width <= 2:
        return

    # 1. Decide orientation: Divide horizontally or vertically?
    # If it's wider than it is tall, cut vertically.
    if width > height:
        orientation = 'VERTICAL'
    elif height > width:
        orientation = 'HORIZONTAL'
    else:
        orientation = random.choice(['HORIZONTAL', 'VERTICAL'])

    # 2. Add the wall
    if orientation == 'HORIZONTAL':
        # Choose a random row to draw the wall (avoid edges)
        divide_row = random.randrange(row + 1, row + height - 1, 2)
        
        # Determine where the hole will be
        hole_col = random.randrange(col, col + width, 2)

        # Draw the wall
        for c in range(col, col + width):
            if c != hole_col:
                grid[divide_row][c].make_barrier()
                yield True 

        # Recurse: Process the Top area and Bottom area
        yield from recursive_division(grid, row, col, divide_row - row, width)
        yield from recursive_division(grid, divide_row + 1, col, row + height - divide_row - 1, width)

    else: # VERTICAL
        # Choose a random col
        divide_col = random.randrange(col + 1, col + width - 1, 2)
        
        # Determine hole
        hole_row = random.randrange(row, row + height, 2)

        # Draw
        for r in range(row, row + height):
            if r != hole_row:
                grid[r][divide_col].make_barrier()
                yield True

        # Recurse: Process Left area and Right area
        yield from recursive_division(grid, row, col, height, divide_col - col)
        yield from recursive_division(grid, row, divide_col + 1, height, col + width - divide_col - 1)