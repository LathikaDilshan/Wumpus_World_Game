import pygame # type: ignore
import random
import sys  # Used for system-level operations
import time
import collections # Added for deque in pathfinding

CELL_SIZE = 100
GRID_SIZE = 4
WIDTH = HEIGHT = CELL_SIZE * GRID_SIZE

# === Colors ===
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GOLD = (255, 215, 0)
RED = (200, 0, 0)
BLUE = (0, 0, 255)
GRAY = (200, 200, 200)

# This method runs when a WumpusWorld object is created. It initializes the game state.
class WumpusWorld:
    def __init__(self):
        self.grid_size = GRID_SIZE
        self.agent_pos = (0 ,0)
        self.agent_dir = "right"
        self.has_gold = False
        self.has_arrow = True
        self.wumpus_alive = True
        self.world = self.generate_world() #create the random layout of pits, Wumpus, and gold.
        self.percepts = self.get_percepts()
        self.visited = set() # Track visited cells
        self.visited.add(self.agent_pos)
        self.path_to_exit = [] # To store path back after getting gold

        self.leftcell_value = 0

        


    def generate_world(self):
        world = [[{"pit": False, "wumpus": False, "gold": False} for _ in range(self.grid_size)] for _ in range(self.grid_size)]
        
        # Keep track of occupied positions to prevent overlaps
        occupied_positions = [(0, 0)] # Agent's starting position is always occupied

        # Place Wumpus
        wumpus_pos = (random.randint(0, self.grid_size - 1), random.randint(0, self.grid_size - 1))
        while wumpus_pos in occupied_positions:
            wumpus_pos = (random.randint(0, self.grid_size - 1), random.randint(0, self.grid_size - 1))
        
        world[wumpus_pos[0]][wumpus_pos[1]]["wumpus"] = True
        occupied_positions.append(wumpus_pos)

        # Place Gold
        gold_pos = (random.randint(0, self.grid_size - 1), random.randint(0, self.grid_size - 1))
        while gold_pos in occupied_positions:
            gold_pos = (random.randint(0, self.grid_size - 1), random.randint(0, self.grid_size - 1))
        
        world[gold_pos[0]][gold_pos[1]]["gold"] = True
        occupied_positions.append(gold_pos)

        # Place Pits
        for i in range(self.grid_size):
            for j in range(self.grid_size):
                if (i, j) not in occupied_positions and random.random() < 0.2: # 20% chance for a pit
                    world[i][j]["pit"] = True
                    occupied_positions.append((i, j))

        return world
    

    def get_percepts(self):
        x, y = self.agent_pos
        cell = self.world[x][y]
        percepts = {
            "stench": False,
            "breeze": False,
            "glitter": False,
            "bump": False,
            "scream": False
        }

        for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            nx, ny = x + dx, y + dy
            if 0 <= nx < self.grid_size and 0 <= ny < self.grid_size:
                if self.world[nx][ny]["wumpus"] and self.wumpus_alive:
                    percepts["stench"] = True
                if self.world[nx][ny]["pit"]:
                    percepts["breeze"] = True
                if self.world[nx][ny]["gold"]:
                    percepts["glitter"] = True

        return percepts
    
    def move_forward(self):
        x, y = self.agent_pos
        new_x, new_y = x, y
        
        # Calculate new position based on current direction
        if self.agent_dir == "up":
            new_x -= 1
        elif self.agent_dir == "down":
            new_x += 1
        elif self.agent_dir == "left":
            new_y -= 1
        elif self.agent_dir == "right":
            new_y += 1

        # Check if the new position is within bounds
        if 0 <= new_x < self.grid_size and 0 <= new_y < self.grid_size:
            self.agent_pos = (new_x, new_y)
            self.visited.add(self.agent_pos) # Add new position to visited set
            self.percepts = self.get_percepts()
            self.percepts["bump"] = False # Clear bump if moved successfully
        else:
            self.percepts["bump"] = True 

    def turn_right(self):
        dirs = ["up", "right", "down", "left"]
        idx = dirs.index(self.agent_dir)
        self.agent_dir = dirs[(idx + 1) % 4]
        self.percepts = self.get_percepts()
        self.percepts["bump"] = False

    def turn_left(self):
        dirs = ["up", "right", "down", "left"]
        idx = dirs.index(self.agent_dir)
        self.agent_dir = dirs[(idx - 1) % 4]
        self.percepts = self.get_percepts()
        self.percepts["bump"] = False

    def grab_gold(self):
        x, y = self.agent_pos
        if self.world[x][y]["gold"]:
            self.has_gold = True
            self.world[x][y]["gold"] = False
            # self.percepts["glitter"] = False
            print("Gold grabbed!")

            self.path_to_exit = self.find_path_to_exit()
            return True
        return False
    
    def shoot_arrow(self):
        if not self.has_arrow:
            print("No arrow left!")
            return False

        self.has_arrow = False 

        x, y = self.agent_pos
        wumpus_killed = False

        target_cells = []

        
        if self.agent_dir == "up":
            for i in range(x - 1, -1, -1):
                target_cells.append((i, y))
        elif self.agent_dir == "down":
            for i in range(x + 1, self.grid_size):
                target_cells.append((i, y))
        elif self.agent_dir == "left":
            for j in range(y - 1, -1, -1):
                target_cells.append((x, j))
        elif self.agent_dir == "right":
            for j in range(y + 1, self.grid_size):
                target_cells.append((x, j))

        for tx, ty in target_cells:
            if self.world[tx][ty]["wumpus"] and self.wumpus_alive:
                self.wumpus_alive = False
                self.percepts["scream"] = True
                print("Wumpus killed!")
                wumpus_killed = True
                break 
        return wumpus_killed

    def is_game_over(self):
        x, y = self.agent_pos
        cell = self.world[x][y]
        if cell["pit"]:
            return "lose"
        if cell["wumpus"] and self.wumpus_alive:
            return "lose"
        if self.has_gold and self.agent_pos == (0, 0):
            return "win"
        return "continue"

    
    def find_path_to_exit(self):
        start = self.agent_pos
        end = (0, 0)
        
        if start == end:
            return []

        queue = collections.deque([(start, [])]) 
        visited_path_finding = {start} 

        while queue:
            current_pos, path_so_far = queue.popleft()

            for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                next_x, next_y = current_pos[0] + dx, current_pos[1] + dy
                next_pos = (next_x, next_y)

                if 0 <= next_x < self.grid_size and 0 <= next_y < self.grid_size and \
                   next_pos not in visited_path_finding and \
                   not self.world[next_x][next_y]["pit"] and \
                   not (self.world[next_x][next_y]["wumpus"] and self.wumpus_alive):

                    new_path = path_so_far + [next_pos]
                    if next_pos == end:
                        moves = []
                        current = start
                        for step in new_path:
                            if step[0] < current[0]: # Moving up
                                moves.append("up")
                            elif step[0] > current[0]: # Moving down
                                moves.append("down")
                            elif step[1] < current[1]: # Moving left
                                moves.append("left")
                            elif step[1] > current[1]: # Moving right
                                moves.append("right")
                            current = step
                        return moves

                    visited_path_finding.add(next_pos)
                    queue.append((next_pos, new_path))
        return [] 
    
def draw_grid(screen):
    for x in range(0, WIDTH, CELL_SIZE):
        for y in range(0, HEIGHT, CELL_SIZE):
            pygame.draw.rect(screen, GRAY, pygame.Rect(x, y, CELL_SIZE, CELL_SIZE), 1)

def draw_entities(screen, world, agent_pos, percepts, wumpus_alive):
    font = pygame.font.SysFont(None, 20)
    for i in range(GRID_SIZE):
        for j in range(GRID_SIZE):
            cell = world[i][j]
            x = j * CELL_SIZE
            y = i * CELL_SIZE

            if cell["pit"]:
                pygame.draw.circle(screen, BLACK, (x + 50, y + 50), 15)
            # Only draw wumpus if it's alive
            if cell["wumpus"] and wumpus_alive:
                pygame.draw.circle(screen, RED, (x + 50, y + 50), 15)
            if cell["gold"]:
                pygame.draw.circle(screen, GOLD, (x + 50, y + 50), 10)

    # Draw agent
    ax, ay = agent_pos
    pygame.draw.rect(screen, BLUE, (ay * CELL_SIZE + 25, ax * CELL_SIZE + 25, 50, 50))

    # Percepts
    text = ""
    if percepts["stench"]:
        text += "S "
    if percepts["breeze"]:
        text += "B "
    if percepts["glitter"]:
        text += "G "
    if percepts["bump"]:
        text += "X "
    if percepts["scream"]:
        text += "!"

    if text:
        label = font.render(text.strip(), True, BLACK)
        screen.blit(label, (ay * CELL_SIZE + 5, ax * CELL_SIZE + 5))


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Wumpus World")

    env = WumpusWorld()
    clock = pygame.time.Clock()

    running = True
    auto_step = 0

    while running:
        screen.fill(WHITE)
        draw_grid(screen)
        draw_entities(screen, env.world, env.agent_pos, env.percepts, env.wumpus_alive)
        pygame.display.flip()

        result = env.is_game_over()
        if result == "win":
            print("You Win! You returned to the start with the gold!")
            time.sleep(3) 
            running = False 
        elif result == "lose":
            print("You Lose! You fell into a pit or were eaten by the Wumpus!")
            time.sleep(3) 
            running = False

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        if auto_step % 30 == 0 and running: 
            if env.has_gold:
                if env.agent_pos == (0,0):
                    pass  # already at start
                elif env.path_to_exit:
                    next_move_dir = env.path_to_exit.pop(0)
                    
                    current_dir_index = ["up", "right", "down", "left"].index(env.agent_dir)
                    target_dir_index = ["up", "right", "down", "left"].index(next_move_dir)
                    
                    turns_needed = (target_dir_index - current_dir_index + 4) % 4
                    
                    for _ in range(turns_needed):
                        env.turn_right()
                    
                    env.move_forward()
                    print(f"Returning to start: Moving {next_move_dir} to {env.agent_pos}")
                else: 
                    
                    print("Agent has gold but no clear path to exit, attempting simple movement.")
                    
                    if env.percepts["breeze"] or env.percepts["bump"]:
                        env.turn_right()
                    else:
                        env.move_forward()

            
            else:
                
                if env.percepts["glitter"]:
                    print("Perceived Glitter! Grabbing gold.")
                    # env.grab_gold()
                    
                elif env.percepts["stench"] and env.has_arrow:
                    print("Perceived Stench! Shooting arrow.")
                    env.shoot_arrow()
                    env.percepts = env.get_percepts()

                elif env.percepts["breeze"] or env.percepts["bump"]:
                    print("Perceived Breeze or Bump! Turning right.")
                    env.turn_right()
                    env.move_forward()

                
                else:
                    current_x, current_y = env.agent_pos
                    
                    next_x, next_y = current_x, current_y 
                    if env.agent_dir == "up":
                        next_x -= 1
                    elif env.agent_dir == "down":
                        next_x += 1
                    elif env.agent_dir == "left":
                        next_y -= 1
                    elif env.agent_dir == "right":
                        next_y += 1

                    if 0 <= next_x < env.grid_size and 0 <= next_y < env.grid_size and (next_x, next_y) not in env.visited:
                        print(f"Moving forward to unvisited cell ({next_x}, {next_y}).")
                        env.move_forward()
                    else:
                        print("Next cell is visited or leads to a wall. Turning right.")
                        env.turn_right()
        
        auto_step += 1
        clock.tick(10) 

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()