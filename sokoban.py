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

    # Tasca 1: Estats inicials i finals.
    for row in range(sokoban.num_rows):
        for col in range(sokoban.num_cols):
            item = sokoban.cells[row][col]
            if item == WALL:
                continue
            # TODO: Gestiona cada símbol del tauler i afegeix
            # les restriccions corresponents als estats.
            pass

    # Tasca 2: Ocupació de les cel·les.
    # TODO: Genera les restriccions d'ocupació
    # per a totes les cel·les i tots els passos d'estat.

    # Tasques 2-5: Accions, persistència i conflictes
    for s in range(max_steps):
        changes = defaultdict(list)
        for player in players:
            actions = []

            # Tasca 3: Accions de moviment i d'empenta.
            # TODO: Genera les accions candidates per a aquest
            # jugador i aquest torn.
            # Afegeix-ne les precondicions i els efectes,
            # omple actions i actualitza changes.

            # TODO: Selecciona exactament una acció
            # per a aquest jugador i aquest torn.
            pass
            # TODO: Conserva la informació sobre la propietat
            # de les accions necessària per gestionar els conflictes.

        # Tasca 4: Clàusules explicatives de persistència
        for row in range(sokoban.num_rows):
            for col in range(sokoban.num_cols):
                if sokoban.cells[row][col] == WALL:
                    continue

                cell_changes = changes.get((row, col), [])
                for item in occupants:
                    before = cell(pool, row, col, item, s)
                    after = cell(pool, row, col, item, s+1)
                    # TODO: Afegeix les restriccions CNF
                    # corresponents a aquest cas.
                    pass

                # Tasca 5: Accions en conflicte de jugadors diferents.
                # TODO: Troba les parelles d'accions incompatibles
                # i afegeix-ne les restriccions corresponents.



    # Elimina aquesta protecció quan hagis completat
    # totes les restriccions CNF.
    raise NotImplementedError("Completa primer les restriccions CNF.")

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
