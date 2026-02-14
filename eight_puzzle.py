import heapq
from copy import deepcopy
import time


trivial   = [[1, 2, 3],
             [4, 5, 6],
             [7, 8, 0]]

very_easy = [[1, 2, 3],
             [4, 5, 6],
             [7, 0, 8]]

easy      = [[1, 2, 0],
             [4, 5, 3],
             [7, 8, 6]]

doable    = [[0, 1, 2],
             [4, 5, 3],
             [7, 8, 6]]

oh_boy    = [[8, 7, 1],
             [6, 0, 2],
             [5, 4, 3]]

#goal state
eight_goal_state = [[1, 2, 3],
                    [4, 5, 6],
                    [7, 8, 0]]


class Node:
    """
    A node in the search tree.

    Fields that mirror the pseudocode:
        state      -- the puzzle grid (list of lists); analogous to node.STATE
        parent     -- the Node we came from (None for root)
        operator   -- the move that produced this node ('up','down','left','right')
        depth      -- g(n): number of moves from the initial state
        path_cost  -- same as depth for this uniform-cost problem (g(n))
    """

    def __init__(self, state, parent=None, operator=None, depth=0):
        self.state     = state      # node.STATE in pseudocode
        self.parent    = parent
        self.operator  = operator   # problem.OPERATORS element that created this node
        self.depth     = depth
        self.path_cost = depth      # g(n) -- each move costs 1

    def __lt__(self, other):
        """Required by heapq when two priorities are equal."""
        return self.path_cost < other.path_cost


class Problem:
    """
    Defines an n-puzzle problem.

    Designed to be general: works for 8-puzzle (3x3), 15-puzzle (4x4), etc.
    """

    def __init__(self, initial_state, goal_state=None):
        self.initial_state = initial_state
        self.size = len(initial_state)

        if goal_state is None:
            self.goal_state = self._generate_goal_state()
        else:
            self.goal_state = goal_state

    def _generate_goal_state(self):
        """
        Build the goal state
        """
        goal = []
        num  = 1
        for i in range(self.size):
            row = []
            for j in range(self.size):
                if i == self.size - 1 and j == self.size - 1:
                    row.append(0)   # blank tile
                else:
                    row.append(num)
                    num += 1
            goal.append(row)
        return goal
    

#Returns true if current state = goal state
    def goal_test(self, state):
        return state == self.goal_state

    def _find_blank(self, state):
        """Return (row, col) of the blank tile (0)."""
        for i in range(self.size):
            for j in range(self.size):
                if state[i][j] == 0:p
                    return i, j

    def expand(self, node):
        """
        Generates all children reachable in one legal move from node.state.
        Move names describe the direction the *blank* tile slides.
        Each move has uniform cost 1, so child.path_cost = node.path_cost + 1.
        """
        children = []
        blank_r, blank_c = self._find_blank(node.state)

        # (row_delta, col_delta, operator_name)
        operators = [
            (-1,  0, 'up'),
            ( 1,  0, 'down'),
            ( 0, -1, 'left'),
            ( 0,  1, 'right'),
        ]

        for dr, dc, op in operators:
            new_r, new_c = blank_r + dr, blank_c + dc

            # Ignore moves that step outside the grid boundary
            if not (0 <= new_r < self.size and 0 <= new_c < self.size):
                continue

#swap
            new_state = deepcopy(node.state)
            new_state[blank_r][blank_c] = new_state[new_r][new_c]
            new_state[new_r][new_c]     = 0

            child = Node(
                state    = new_state,
                parent   = node,
                operator = op,
                depth    = node.depth + 1,
            )
            children.append(child)

        return children


def h_misplaced_tile(state, goal_state):
    """
    Misplaced Tile heuristic h(n).
    """
    count = 0
    size  = len(state)
    for i in range(size):
        for j in range(size):
            if state[i][j] != 0 and state[i][j] != goal_state[i][j]:
                count += 1
    return count


def h_manhattan_distance(state, goal_state):
    """
    Manhattan Distance heuristic h(n).
    h(n) = sum over all tiles of |current_row - goal_row| + |current_col - goal_col|
    """
    size = len(state)

    # Build lookup: tile_value -> (goal_row, goal_col)
    goal_pos = {}
    for i in range(size):
        for j in range(size):
            if goal_state[i][j] != 0:
                goal_pos[goal_state[i][j]] = (i, j)

    dist = 0
    for i in range(size):
        for j in range(size):
            tile = state[i][j]
            if tile != 0:
                gr, gc  = goal_pos[tile]
                dist   += abs(i - gr) + abs(j - gc)
    return dist


# ===========================================================================
# Queueing functions  (one per algorithm -- passed into general_search)
# ===========================================================================

def queueing_function_ucs(node, problem):

    #f(n) = g(n)  because h(n) is hardcoded to 0 (per assignment spec).

    return node.path_cost


def queueing_function_misplaced(node, problem):
    #f(n) = g(n) + h_misplaced(n)
    return node.path_cost + h_misplaced_tile(node.state, problem.goal_state)


def queueing_function_manhattan(node, problem):
    #f(n) = g(n) + h_manhattan(n)
    return node.path_cost + h_manhattan_distance(node.state, problem.goal_state)



def general_search(problem, queueing_function):
    """
    Returns:
        (solution_node, stats_dict)  on success, where stats_dict holds
            nodes_expanded, max_queue_size, goal_depth
        (None, None) on failure
    """

    nodes_expanded = 0
    max_queue_size = 0

    # MAKE-NODE(problem.INITIAL-STATE)
    initial_node = Node(state=deepcopy(problem.initial_state))

    # MAKE-QUEUE(...) -- seed the priority queue with the initial node
    # Each entry: (f_value, tie_break, node)
    tie_break = 0
    nodes = [(queueing_function(initial_node, problem), tie_break, initial_node)]
    heapq.heapify(nodes)

    # Explored set -- hashable representation of already-expanded states
    explored = set()

    def to_tuple(state):
        return tuple(tuple(row) for row in state)

    # ---- main loop (mirrors "loop do ... end" from pseudocode) -----------
    while True:

        # if EMPTY(nodes) then return "failure"
        if not nodes:
            return None, None

        max_queue_size = max(max_queue_size, len(nodes))


        f_val, _, node = heapq.heappop(nodes)


        h_val = f_val - node.path_cost

        # if problem.GOAL-TEST(node.STATE) succeeds then return node
        if problem.goal_test(node.state):
            stats = {
                'nodes_expanded': nodes_expanded,
                'max_queue_size': max_queue_size,
                'goal_depth':     node.depth,
            }
            return node, stats

        # Skip states we have already expanded via a cheaper (or equal) path
        key = to_tuple(node.state)
        if key in explored:
            continue
        explored.add(key)

        # Print expanded node -- format matches the assignment sample trace
        print(f"The best state to expand with a g(n) = {node.path_cost} "
              f"and h(n) = {h_val} is...")
        print_puzzle(node.state)
        print("Expanding this node...\n")

        nodes_expanded += 1

        for child in problem.expand(node):
            if to_tuple(child.state) not in explored:
                tie_break += 1
                heapq.heappush(nodes,
                               (queueing_function(child, problem),
                                tie_break,
                                child))

def print_puzzle(state):

    #Print the puzzle grid one row per line.

    for row in state:
        print(row)


def print_solution(solution_node, stats, elapsed):
    #Print goal announcement and statistics (matches sample trace format).
    print("\nGoal state!\n")
    print(f"Solution depth was {stats['goal_depth']}")
    print(f"Number of nodes expanded: {stats['nodes_expanded']}")
    print(f"Max queue size: {stats['max_queue_size']}")
    print(f"Time elapsed: {elapsed:.2f} seconds")


def solution_path(node):

    #Return list of states

    path = []
    while node is not None:
        path.append(node.state)
        node = node.parent
    return list(reversed(path))



def init_default_puzzle_mode():
    """
    Prompt the user to select a built-in puzzle by difficulty (0-4).
    Returns the chosen initial state.
    """
    selected_difficulty = input(
        "You wish to use a default puzzle. "
        "Please enter a desired difficulty on a scale from 0 to 4.\n"
        "  0 = Trivial\n  1 = Very Easy\n  2 = Easy\n  3 = Doable\n  4 = Oh Boy\n"
    ).strip()

    if selected_difficulty == '0':
        print("Difficulty of 'Trivial' selected.")
        return trivial
    if selected_difficulty == '1':
        print("Difficulty of 'Very Easy' selected.")
        return very_easy
    if selected_difficulty == '2':
        print("Difficulty of 'Easy' selected.")
        return easy
    if selected_difficulty == '3':
        print("Difficulty of 'Doable' selected.")
        return doable
    if selected_difficulty == '4':
        print("Difficulty of 'Oh Boy' selected.")
        return oh_boy

    print("Invalid selection; defaulting to Trivial.")
    return trivial


def select_and_init_algorithm(puzzle):
    """
    Ask which algorithm to run, then run general_search with the
    appropriate queueing function.
    Mirrors select_and_init_algorithm() in the sample code.
    """
    algorithm = input(
        "Select algorithm. (1) for Uniform Cost Search, "
        "(2) for the Misplaced Tile Heuristic, "
        "or (3) the Manhattan Distance Heuristic.\n"
    ).strip()

    algo_map = {
        '1': ("Uniform Cost Search",    queueing_function_ucs),
        '2': ("A* Misplaced Tile",       queueing_function_misplaced),
        '3': ("A* Manhattan Distance",   queueing_function_manhattan),
    }

    if algorithm not in algo_map:
        print("Invalid choice; defaulting to Uniform Cost Search.")
        algorithm = '1'

    name, qfunc = algo_map[algorithm]
    print(f"\nRunning {name}...\n")

    problem = Problem(puzzle)

    start            = time.time()
    solution, stats  = general_search(problem, qfunc)
    elapsed          = time.time() - start

    if solution:
        print_solution(solution, stats, elapsed)
    else:
        print("No solution exists for this puzzle configuration.")


# ===========================================================================
# Main driver  -- mirrors the sample code's main()
# ===========================================================================

def main():
    """
    Entry point.  Structure mirrors the sample main():

        puzzle_mode = input("Welcome to an 8-Puzzle Solver ...")
        if puzzle_mode == "1":  select_and_init_algorithm(init_default_puzzle_mode())
        if puzzle_mode == "2":  enter rows manually, then run algorithm
    """

    puzzle_mode = input(
        "Welcome to an 8-Puzzle Solver. "
        "Type '1' to use a default puzzle, or '2' to create your own.\n"
    ).strip()

    if puzzle_mode == '1':
        select_and_init_algorithm(init_default_puzzle_mode())

    elif puzzle_mode == '2':
        print(
            "Enter your puzzle, using a zero to represent the blank. "
            "Please only enter valid 8-puzzles. Enter the puzzle delimiting "
            "the numbers with a space. RET only when finished.\n"
        )

        # Read three rows -- mirrors the sample code exactly
        puzzle_row_one   = input("Enter the first row: ").split()
        puzzle_row_two   = input("Enter the second row: ").split()
        puzzle_row_three = input("Enter the third row: ").split()

        # Convert strings to ints
        for i in range(3):
            puzzle_row_one[i]   = int(puzzle_row_one[i])
            puzzle_row_two[i]   = int(puzzle_row_two[i])
            puzzle_row_three[i] = int(puzzle_row_three[i])

        user_puzzle = [puzzle_row_one, puzzle_row_two, puzzle_row_three]
        select_and_init_algorithm(user_puzzle)

    else:
        print("Invalid choice; using Trivial default puzzle.")
        select_and_init_algorithm(trivial)


if __name__ == "__main__":
    main()



