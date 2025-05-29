from typing import List, Tuple, Dict, Set


from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from pydantic import BaseModel

from cvc5.pythonic import Bool, And, Or, Not, Solver, Implies, sat

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class GridReq(BaseModel):
    grid: List[List[int]]


def get_groups(grid: List[List[int]]):
    group_map: Dict[int, Set[Tuple[int, int]]] = {}
    n = len(grid)
    for i in range(n):
        for j in range(n):
            elem = grid[i][j]
            if elem not in group_map:
                group_map[elem] = set()
            group_map[elem].add((i, j))

    return group_map

def get_neighbors(x, y, n) -> Set[Tuple[int, int]]:
    neighbors = set()
    for i in range(x - 1, x + 2, 2):
        for j in range(y - 1, y + 2, 2):
            if (x == i and y == j) or i < 0 or i >= n or j < 0 or j >= n:
                continue
            neighbors.add((i, j))
    return neighbors

def get_edges(grid: List[List[int]]) -> Dict[Tuple[int, int], Set[Tuple[int, int]]]:
    n = len(grid)

    result = {}
    for i in range(n):
        for j in range(n):
            elem = grid[i][j]
            edges = set(filter(lambda c: elem != grid[c[0]][c[1]], get_neighbors(i, j, n)))
            if len(edges) != 0:
                result[(i, j)] = edges

    return result

def at_most_one(elems: List[Bool]):
    n = len(elems)

    at_most_one_list = [
        Or(Not(elems[i]),
           Not(elems[j])) for i in range(n - 1) for j in range(i + 1, n)
    ]

    if len(at_most_one_list) == 1:
        return at_most_one_list[0]

    return And(*at_most_one_list)

def exactly_one(elems: List[Bool]):
    if len(elems) == 1:
        return elems[0]

    return And(
        Or(*elems),
        at_most_one(elems),
    )


@app.post("/solve/")
def handle_solve(grid_req: GridReq):
    n = len(grid_req.grid)
    if not 3 <= n <= 10:
        raise HTTPException(status_code=400, detail="Invalid grid size, needs to be between 3 and 10.")

    for row in grid_req.grid:
        if len(row) != n:
            raise HTTPException(status_code=400, detail=f"Needs to be square got {n} x {len(row)}")

    for row in grid_req.grid:
        print(row)

    grid = []
    for i in range(n):
        row = []
        for j in range(n):
            row.append(Bool(f"x_{i}_{j}"))
        grid.append(row)

    groups = get_groups(grid_req.grid)

    # make sure there is only one row
    # make sure there is one column
    # make sure there is only one per group

    s = Solver()

    for row in grid:
        s.append(exactly_one(row))

    for j in range(n):
        s.append(exactly_one([grid[i][j] for i in range(n)]))

    for group in groups:
        s.append(exactly_one([grid[i][j] for (i, j) in groups[group]]))

    edges = get_edges(grid_req.grid)
    for (i, j), neighbors in edges.items():
        s.append(at_most_one([grid[i][j], *[grid[k][l] for (k, l) in neighbors]]))

    if s.check() != sat:
        raise HTTPException(status_code=404, detail="No solution found.")


    result = s.model()

    api_return = []
    for row in grid:
        api_return.append([1 if result[row[i]] else 0 for i in range(n)])

    print("====== SOLUTION  ======")
    for row in api_return:
        print(row)

    return api_return

