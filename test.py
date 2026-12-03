# Integrants del grup: Joel Balague Rebert i Jan Pros Rubinat

# Exercici de codificació SAT multijugador
# Completa els blocs TODO amb codi Python i restriccions CNF.
# Utilitza les funcions auxiliars de variables existents perquè
# la descodificació del pla funcioni correctament.
# Els passos d'estat són de 0 a max_steps.
# Els torns d'acció són de 0 a max_steps-1.
# changes[(row, col)] ha de contenir les accions candidates
# que modifiquen aquella cel·la.
# actions ha de contenir les accions candidates de moviment
# i d'empenta d'aquest jugador per al torn.

import sys
from collections import defaultdict

from paramita.containers import CnfFormula
from paramita.modelling import DimacsVariablePool
from paramita.solvers import SatSolver

from visualize_sokoban import render_solution

WALL = '#'
PLAYER = '@'
SECOND_PLAYER = '&'
BOX = '$'
BOX_ON_GOAL = '*'
GOAL = '.'
FLOOR = ' '


def cell(pool, row, col, item, step):
    return pool.get_variable('Cell_{:d}_{:d}_{:s}_{:d}'.format(row, col, item, step))


def move_player(pool, row, col, direction, step, player='P'):
    return pool.get_variable(f"move_player_{row}_{col}_{direction}_{step}_{player}")


def move_box(pool, row, col, direction, step, player='P'):
    return pool.get_variable(f"move_box_{row}_{col}_{direction}_{step}_{player}")


def read_sokoban(path):
    cells = []
    with open(path, 'r', encoding='utf-8') as file:
        for line in file:
            cells.append(list(line.rstrip('\n')))

    max_len = max(len(row) for row in cells)
    padded_cells = [row + [' '] * (max_len - len(row)) for row in cells]
    allowed = {WALL, PLAYER, SECOND_PLAYER, BOX, BOX_ON_GOAL, GOAL, FLOOR}
    counts = {PLAYER: 0, SECOND_PLAYER: 0}

    for row in padded_cells:
        for item in row:
            if item not in allowed:
                raise ValueError(f"Símbol del tauler desconegut: {item!r}")
            if item in counts:
                counts[item] += 1

    if counts[PLAYER] != 1 or counts[SECOND_PLAYER] != 1:
        raise ValueError("El tauler ha de contenir exactament un @ i un &.")

    for row in padded_cells:
        print(''.join(row))

    return Sokoban_puzzle(padded_cells, len(padded_cells), max_len)


class Sokoban_puzzle:
    def __init__(self, cells, num_rows=None, num_cols=None):
        self.cells = cells
        self.num_rows = num_rows
        self.num_cols = num_cols


def at_most_one(lits):
    clauses = []
    for i in range(len(lits) - 1):
        for j in range(i + 1, len(lits)):
            v1 = lits[i]
            v2 = lits[j]
            clauses.append([-v1, -v2])
    return clauses


def at_least_one(lits):
    return [list(lits)]


def exactly_one(lits):
    return at_least_one(lits) + at_most_one(lits)


def solve(path, max_steps):

    cnf = CnfFormula()
    pool = DimacsVariablePool()
    sokoban = read_sokoban(path)
   
    players = ('P', 'P2')
    occupants = (*players, 'B', 'F')

    #?Definim les direccions
    directions = {
        'up': (-1, 0),
        'down': (1, 0),
        'left': (0, -1),
        'right': (0, 1)
    }

# Tasca 1: Estats inicials i finals.

    goal_cells = []

    for row in range(sokoban.num_rows):
        for col in range(sokoban.num_cols):
            item = sokoban.cells[row][col]

            if item == WALL:
                continue

            # Guardem les caselles que són objectius.
            if item == GOAL or item == BOX_ON_GOAL:
                goal_cells.append((row, col))

            # Determinem quin element ocupa inicialment la casella.
            if item == PLAYER:
                initial = 'P'
            elif item == SECOND_PLAYER:
                initial = 'P2'
            elif item == BOX or item == BOX_ON_GOAL:
                initial = 'B'
            else:
                initial = 'F'

            # Fixem l'estat inicial de tots els elements.
            for occupant in occupants:
                variable = cell(pool, row, col, occupant, 0)

                if occupant == initial:
                    cnf.add_clause([variable])
                else:
                    cnf.add_clause([-variable])

            # Estat final: les caixes només poden estar
            # situades sobre caselles objectiu.
            for occupant in occupants:
                variable = cell(
                    pool, row, col, occupant, max_steps
                )

                if occupant == 'B' and (row, col) not in goal_cells:
                    cnf.add_clause([-variable])

# Tasca 2: Ocupació de les cel·les.

    for s in range(max_steps + 1):

        player_positions = {
            player: [] for player in players
        }

        for row in range(sokoban.num_rows):
            for col in range(sokoban.num_cols):

                if sokoban.cells[row][col] == WALL:
                    continue

                # Variables que indiquen qui ocupa la casella.
                cell_occupants = [
                    cell(pool, row, col, item, s)
                    for item in occupants
                ]

                # Exactament un ocupant per casella.
                for clause in exactly_one(cell_occupants):
                    cnf.add_clause(clause)

                # Guardem les posicions possibles dels jugadors.
                for player in players:
                    player_positions[player].append(
                        cell(pool, row, col, player, s)
                    )

        # Cada jugador ha d'estar en una única casella.
        for player in players:
            for clause in exactly_one(player_positions[player]):
                cnf.add_clause(clause)

    # TODO: Genera les restriccions d'ocupació
    # per a totes les cel·les i tots els passos d'estat.

    # Tasques 2-5: Accions, persistència i conflictes
    
        # Tasques 2-5: Accions, persistència i conflictes
        for s in range(max_steps):

            changes = defaultdict(list)
            player_actions = []

            for player in players:
                actions = []

                # Recorrem totes les caselles del tauler.
                for row in range(sokoban.num_rows):
                    for col in range(sokoban.num_cols):

                        if sokoban.cells[row][col] == WALL:
                            continue

                        # Provem les quatre direccions.
                        for direction, (dr, dc) in directions.items():

                            nr = row + dr
                            nc = col + dc

                            # Comprovem que la destinació sigui vàlida.
                            if not (
                                0 <= nr < sokoban.num_rows
                                and 0 <= nc < sokoban.num_cols
                            ):
                                continue

                            if sokoban.cells[nr][nc] == WALL:
                                continue

                            # ACCIO 1: CAMINAR

                            action = move_player(
                                pool, row, col,
                                direction, s, player
                            )

                            # Precondicions:
                            # El jugador és a l'origen.
                            # La destinació està lliure.

                            cnf.add_clause([
                                -action,
                                cell(pool, row, col, player, s)
                            ])

                            cnf.add_clause([
                                -action,
                                cell(pool, nr, nc, 'F', s)
                            ])

                            # Efectes:
                            # L'origen queda lliure.
                            # El jugador ocupa la destinació.

                            cnf.add_clause([
                                -action,
                                cell(pool, row, col, 'F', s+1)
                            ])

                            cnf.add_clause([
                                -action,
                                cell(pool, nr, nc, player, s+1)
                            ])

                            actions.append(action)

                            # Registrem les caselles modificades.
                            changes[(row, col)].append(action)
                            changes[(nr, nc)].append(action)

                            player_actions.append((
                                player,
                                action,
                                {(row, col), (nr, nc)}
                            ))

                            # ACCIO 2: MOURE UNA CAIXA

                            br = nr + dr
                            bc = nc + dc

                            # Comprovem que la casella posterior
                            # a la caixa estigui dins del tauler.
                            if not (
                                0 <= br < sokoban.num_rows
                                and 0 <= bc < sokoban.num_cols
                            ):
                                continue

                            if sokoban.cells[br][bc] == WALL:
                                continue

                            push = move_box(
                                pool, row, col,
                                direction, s, player
                            )

                            # Precondicions:
                            # El jugador està a l'origen.
                            # Hi ha una caixa al davant.
                            # La casella posterior està lliure.

                            cnf.add_clause([
                                -push,
                                cell(pool, row, col, player, s)
                            ])

                            cnf.add_clause([
                                -push,
                                cell(pool, nr, nc, 'B', s)
                            ])

                            cnf.add_clause([
                                -push,
                                cell(pool, br, bc, 'F', s)
                            ])

                            # Efectes:
                            # L'origen queda lliure.
                            # El jugador ocupa la posició de la caixa.
                            # La caixa es desplaça una casella.

                            cnf.add_clause([
                                -push,
                                cell(pool, row, col, 'F', s+1)
                            ])

                            cnf.add_clause([
                                -push,
                                cell(pool, nr, nc, player, s+1)
                            ])

                            cnf.add_clause([
                                -push,
                                cell(pool, br, bc, 'B', s+1)
                            ])

                            actions.append(push)

                            # Registrem les tres caselles modificades.
                            modified = {
                                (row, col),
                                (nr, nc),
                                (br, bc)
                            }

                            for position in modified:
                                changes[position].append(push)

                            player_actions.append((
                                player,
                                push,
                                modified
                            ))

                # Cada jugador ha de fer exactament una accio.
                for clause in exactly_one(actions):
                    cnf.add_clause(clause)

        
        # Tasca 4: Clàusules explicatives de persistència.

        for row in range(sokoban.num_rows):
            for col in range(sokoban.num_cols):

                if sokoban.cells[row][col] == WALL:
                    continue

                # Accions que modifiquen aquesta casella.
                cell_changes = changes.get((row, col), [])

                for item in occupants:

                    before = cell(
                        pool, row, col, item, s
                    )

                    after = cell(
                        pool, row, col, item, s+1
                    )

                    # Si l'element hi és abans,
                    # hi continuarà sent després,
                    # tret que alguna acció modifiqui la casella.

                    cnf.add_clause(
                        [-before, after] + cell_changes
                    )

                    # Si l'element hi és després,
                    # també hi havia de ser abans,
                    # tret que alguna acció modifiqui la casella.

                    cnf.add_clause(
                        [-after, before] + cell_changes
                    )

        # Tasca 5: Accions en conflicte de jugadors diferents.
        # i afegeix-ne les restriccions corresponents.
                

        for i in range(len(player_actions)):

            player1, action1, cells1 = player_actions[i]

            for j in range(i + 1, len(player_actions)):

                player2, action2, cells2 = player_actions[j]

                # Només comprovem accions de jugadors diferents.
                if player1 == player2:
                    continue

                # Comprovem si modifiquen alguna mateixa casella.
                if cells1.intersection(cells2):

                    # No poden executar-se simultàniament.
                    cnf.add_clause([
                        -action1,
                        -action2
                    ])


    # Elimina aquesta protecció quan hagis completat
    # totes les restriccions CNF.
    #raise NotImplementedError("Completa primer les restriccions CNF.")

    solver = SatSolver.from_name("Cadical300")
    solver.add_clauses(cnf.clauses())
    has_solution = solver.solve()
    print('Hi ha una solució?', has_solution)

    if has_solution:
        true_literals = [
            pool.decode_literal(lit) for lit in solver.model() if lit > 0
        ]
        true_moves = [
            value for value in true_literals
            if value is not None and value.name.startswith('move_')
        ]

        actions = [[''] * len(players) for _ in range(max_steps)]
        for move in true_moves:
            _, _, _, _, direction, step, player = move.name.split('_')
            actions[int(step)][players.index(player)] = direction[0]

        if any(not direction for turn in actions for direction in turn):
            raise RuntimeError(
                "Al model li falta una acció per a un jugador. "
                "Comprova les restriccions del nombre d'accions "
                "i els noms de les variables."
            )

        print(actions)
        render_solution(sokoban.cells, actions)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Ús: python sokoban.py INSTÀNCIA TORNS")
    solve(sys.argv[1], int(sys.argv[2]))
