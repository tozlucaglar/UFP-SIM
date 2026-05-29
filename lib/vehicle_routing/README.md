# Vehicle Routing Solver

A Python class that formulates and solves capacitated Vehicle Routing Problems (VRP) using Google OR-Tools. Given a cost matrix, depot indices, customer destinations with demands, and vehicle capacities, it computes optimized routes.


---

## Requirements

- Python 3.7+
- [OR-Tools](https://developers.google.com/optimization) (install with `pip install ortools`)
- A `config.py` defining solver parameters:

  ```python
  from ortools.constraint_solver import routing_enums_pb2

  class Config:
      FIRST_SOLUTION_STRATEGY = {
          'SAVINGS': routing_enums_pb2.FirstSolutionStrategy.SAVINGS,
          # add other strategies as needed
      }
      LOCAL_SEARCH_OPTIONS = {
          'GUIDED_LOCAL_SEARCH': routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH,
          # add other metaheuristics
      }
      LOG_SEARCH = False
      FINAL_TIME_LIM_MIN = 1  # minutes
  ```

## Usage

 ```python
 from solver import VehicleRoutingSolver

  # Example inputs
  cost_matrix = [
      [0, 10, 20, 15],
      [10, 0, 25, 20],
      [20, 25, 0, 30],
      [15, 20, 30, 0]
  ]
  origins = [0]              # single depot at node 0
  destinations = [1, 2, 3]   # customer nodes
  demands = [1, 1, 2]        # demand per customer
  capacities = [4]           # one vehicle with capacity 4

  solver = VehicleRoutingSolver(
      cost_matrix,
      origins,
      destinations,
      demands,
      capacities
  )
  routes = solver.final_solve(
      first_solution_strategy='SAVINGS',
      local_search_option='GUIDED_LOCAL_SEARCH'
  )
  print("Optimized routes:", routes)
 ```

