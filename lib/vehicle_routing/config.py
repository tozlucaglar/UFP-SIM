

from pathlib import Path
from ortools.constraint_solver import routing_enums_pb2

class Config:

	# Verbose log
	LOG_SEARCH = False

	# Minutes to spend evaluating each strategy.
	INIT_TIME_LIM_MIN = 0.1 #60

	# Final evaluation of selected strategy.
	FINAL_TIME_LIM_MIN = 0.1 #8 * 60

	# Define first solution strategies to evaluate.
	FIRST_SOLUTION_STRATEGY = {
		#'AUTOMATIC': routing_enums_pb2.FirstSolutionStrategy.AUTOMATIC,
		'PATH_CHEAPEST_ARC': routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC,
		#'PATH_MOST_CONSTRAINED_ARC': routing_enums_pb2.FirstSolutionStrategy.PATH_MOST_CONSTRAINED_ARC,
		#'EVALUATOR_STRATEGY': routing_enums_pb2.FirstSolutionStrategy.EVALUATOR_STRATEGY,
		'SAVINGS': routing_enums_pb2.FirstSolutionStrategy.SAVINGS,
		#'SWEEP': routing_enums_pb2.FirstSolutionStrategy.SWEEP,
		'CHRISTOFIDES': routing_enums_pb2.FirstSolutionStrategy.CHRISTOFIDES,
		#'ALL_UNPERFORMED': routing_enums_pb2.FirstSolutionStrategy.ALL_UNPERFORMED,
		#'BEST_INSERTION': routing_enums_pb2.FirstSolutionStrategy.BEST_INSERTION,
		#'PARALLEL_CHEAPEST_INSERTION': routing_enums_pb2.FirstSolutionStrategy.PARALLEL_CHEAPEST_INSERTION,
		#'LOCAL_CHEAPEST_INSERTION': routing_enums_pb2.FirstSolutionStrategy.LOCAL_CHEAPEST_INSERTION,
		#'GLOBAL_CHEAPEST_ARC': routing_enums_pb2.FirstSolutionStrategy.GLOBAL_CHEAPEST_ARC,
		#'LOCAL_CHEAPEST_ARC': routing_enums_pb2.FirstSolutionStrategy.LOCAL_CHEAPEST_ARC,
		#'FIRST_UNBOUND_MIN_VALUE': routing_enums_pb2.FirstSolutionStrategy.FIRST_UNBOUND_MIN_VALUE,
	}

	# Define local search options to evaluate.
	LOCAL_SEARCH_OPTIONS = {
		'NONE': None,
		#'AUTOMATIC': routing_enums_pb2.LocalSearchMetaheuristic.AUTOMATIC,
		#'GREEDY_DESCENT': routing_enums_pb2.LocalSearchMetaheuristic.GREEDY_DESCENT,
		'GUIDED_LOCAL_SEARCH': routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH,
		#'SIMULATED_ANNEALING': routing_enums_pb2.LocalSearchMetaheuristic.SIMULATED_ANNEALING,
		'TABU_SEARCH': routing_enums_pb2.LocalSearchMetaheuristic.TABU_SEARCH,
		#'GENERIC_TABU_SEARCH': routing_enums_pb2.LocalSearchMetaheuristic.GENERIC_TABU_SEARCH,
	}



