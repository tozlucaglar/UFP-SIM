
import os

import io
import time
import json
import tables
import argparse

import numpy as np
import pandas as pd


from config import *
from tqdm import tqdm
from timeit import default_timer as timer
from ortools.constraint_solver import pywrapcp, routing_enums_pb2
from contextlib import redirect_stderr

def format_hhmmss(seconds_total, pos=None):

	"""
	Convert a duration in seconds to a formatted HH:MM:SS string.

	Args:
		seconds_total (int | float): Total number of seconds.
		pos: Unused parameter (kept for compatibility with progress bars).

	Returns:
		str: Formatted string in 'HH:MM:SS' format.
	"""

	return time.strftime('%H:%M:%S', time.gmtime(seconds_total))

class VehicleRoutingSolver:

	"""
	Solver for capacitated vehicle routing problems using Google OR-Tools.

	Attributes:
		cost_matrix (list[list[int]]): Square matrix representing travel costs or durations between nodes.
		vehicle_origin_idx (list[int]): List of depot node indices, one per vehicle (start and end).
		vehicle_capacities (list[int]): List of capacities (e.g., volume or weight) for each vehicle.
		destination_idx (list[int]): List of customer node indices that need to be serviced.
		destination_demands (list[int]): List of demands for each destination node.
		num_vehicles (int): Total number of vehicles (routes).
		num_nodes (int): Total number of nodes (including depots and customers) in the cost matrix.
		node_demands (list[int]): Full-length list of demands over all nodes (zero for depots/non-customers).
		manager (RoutingIndexManager): OR-Tools manager to map between nodes and indices.
		routing (RoutingModel): OR-Tools routing model instance.
		solution (Assignment | None): Stores the assignment returned by OR-Tools after solving.
		routes (list[dict]): Parsed route information after solution is retrieved.
	"""

	def __init__(
		self,
		cost_matrix: list[list[int]],
		vehicle_origin_idx: list[int],
		stops_per_tour: list[int],
		vehicle_duration: int,
		service_time_per_stop: int,
		destination_idx: list[int],
		destination_demands: list[int],
	):

		"""
		Initialize the VehicleRoutingSolver.

		Args:
			cost_matrix (list[list[int]]): NxN matrix of travel costs/durations.
			vehicle_origin_idx (list[int]): Node indices where each vehicle starts/ends.
			vehicle_capacities (list[int]): Capacities for each vehicle.
			destination_idx (list[int]): Indices of nodes that represent customers.
			destination_demands (list[int]): Demand values for each customer node.

		Raises:
			AssertionError: If lengths of destinations and demands mismatch, or
							if lengths of origins and capacities mismatch.
		"""

		# Validate input sizes
		assert len(destination_idx) == len(destination_demands), "Each destination must have a corresponding demand"
		# assert len(vehicle_origin_idx) == len(vehicle_capacities), "Each vehicle must have a capacity"
		assert len(vehicle_origin_idx) == len(stops_per_tour), "Each vehicle must have a stop limit"

		# Assign attributes
		self.cost_matrix = cost_matrix
		self.vehicle_origin_idx = vehicle_origin_idx
		self.destination_idx = destination_idx
		self.destination_demands = destination_demands
		self.stops_per_tour = stops_per_tour
		self.vehicle_duration = vehicle_duration
		self.service_time_per_stop = service_time_per_stop

		# Number of vehicles and total nodes
		self.num_vehicles = len(vehicle_origin_idx)
		self.num_nodes = len(cost_matrix)

		# Assign vehicle IDs as 0,1,...,num_vehicles-1
		self.vehicle_ids = [i for i in range(self.num_vehicles)]

		# # Build a full demand array over all nodes. Non-customers have 0 demand.
		self.node_demands = [0] * self.num_nodes
		for dest, demand in zip(destination_idx, destination_demands):
			self.node_demands[dest] = demand

		# 1 for each customer node, 0 otherwise
		self.node_stops = [0] * self.num_nodes
		for dest in destination_idx:
			self.node_stops[dest] = 1

		# Initialize placeholders for metrics and solution
		self.elapsed_times: list[float] = []
		self.costs: list[int] = []
		self.solution = None
		self.routes: list[dict] = []

		# Initialize OR-Tools manager and routing model
		self.init_routing_manager()

	# def cost_callback(self, from_index, to_index):
	# 	"""
	# 	Callback to return the travel cost (or duration) between two nodes.
	# 	OR-Tools works with "indices" which must be converted to original node indices.
	# 	Args:
	# 		from_index (int): OR-Tools index for the starting location.
	# 		to_index (int): OR-Tools index for the ending location.
	# 	Returns:
	# 		int: Cost/duration between the corresponding nodes in cost_matrix.
	# 	"""
	# 	from_node = self.manager.IndexToNode(from_index)
	# 	to_node = self.manager.IndexToNode(to_index)
	#
	# 	return self.cost_matrix[from_node][to_node]

	# def demand_callback(self, from_index):
	#
	# 	"""
	# 	Callback to return the demand at a given node.
	# 	Args:
	# 		from_index (int): OR-Tools index for the location.
	# 	Returns:
	# 		int: stops (zero if it's not a customer).
	# 	"""
	# 	node = self.manager.IndexToNode(from_index)
	# 	return self.node_demands[node]

	def stop_callback(self, from_index):
		"""
		Return 1 for customer nodes and 0 otherwise.
		Used to constrain the maximum number of stops per route.
		"""
		node = self.manager.IndexToNode(from_index)
		return self.node_stops[node]

	def cost_callback(self, from_index, to_index):
		"""
		Return travel time plus service time when arriving at a customer node.
		"""
		from_node = self.manager.IndexToNode(from_index)
		to_node = self.manager.IndexToNode(to_index)

		travel_time = self.cost_matrix[from_node][to_node]

		# add service time when arriving at a customer node
		service_time = 0
		if to_node in self.destination_idx:
			service_time = self.service_time_per_stop + self.node_demands[from_node]*30 # 5 minutes per stop

		return int(travel_time + service_time)

	def init_routing_manager(self):

		"""
		Initialize OR-Tools RoutingIndexManager and RoutingModel.

		- Creates a RoutingIndexManager mapping nodes to internal indices.
		- Creates a RoutingModel with that manager.
		- Registers the cost and demand callbacks.
		- Sets up the cost dimension (to minimize total travel cost).
		- Sets up the capacity dimension (to enforce vehicle capacities).
		"""

		# Create the manager: mapping between "node indices" [0..num_nodes-1] and OR-Tools indices
		self.manager = pywrapcp.RoutingIndexManager(
			self.num_nodes, # Total number of distinct locations.
			self.num_vehicles, # Total number of routes (vehicles).
			self.vehicle_origin_idx, # Nr of start nodes.
			self.vehicle_origin_idx # Nr of end nodes.
		)

		# Create the routing model using the manager
		self.routing = pywrapcp.RoutingModel(self.manager)

		# Register the cost callback: returns travel cost between two nodes
		time_callback_index  = self.routing.RegisterTransitCallback(self.cost_callback)

		# # Register the demand callback: returns the demand at a node
		# demand_callback_index = self.routing.RegisterUnaryTransitCallback(self.demand_callback)
		stop_callback_index = self.routing.RegisterUnaryTransitCallback(self.stop_callback)

		# Objective
		# Set arc cost evaluator for all vehicles to use cost_callback
		self.routing.SetArcCostEvaluatorOfAllVehicles(time_callback_index)

		# Create a "Cost" dimension to accumulate travel costs per vehicle
		self.routing.AddDimension(
			time_callback_index ,
			0,  						# No slack variable
			self.vehicle_duration,
			# 60 * 60 * 12,  		# Arbitrary large max cost (e.g., 24h in seconds)
			True,  						# Start cumul variables at zero
			'Time' 						# Name of this dimension
		)

		self.routing.AddDimensionWithVehicleCapacity(
			stop_callback_index,
			0,  # no slack
			self.stops_per_tour,  # max stops for each vehicle
			True,
			'Stops'
		)

		# # Create a "Capacity" dimension to track load per vehicle
		# # Each vehicle has its own capacity limit given by self.vehicle_capacities
		# self.routing.AddDimensionWithVehicleCapacity(
		# 	demand_callback_index,
		# 	0,  						# No slack in capacity
		# 	self.vehicle_capacities,	# Capacity for each vehicle
		# 	True,  						# Start cumul variables at zero
		# 	'Capacity'					# Name of this dimension
		# )

	def grid_search_solve(self, search_time_min=Config.INIT_TIME_LIM_MIN):

		"""
		Perform a grid search over first-solution and local-search strategies.

		For each combination of:
		  - FIRST_SOLUTION_STRATEGY
		  - LOCAL_SEARCH_OPTIONS
		this method:
		  1. Builds search parameters.
		  2. Runs SolveWithParameters().
		  3. Stores the resulting total cost and total load if a solution is found.

		Args:
			search_time_min (float): Time limit (in minutes) per solve for local search.

		Returns:
			pd.DataFrame: Sorted DataFrame of grid search results with columns:
						  ['first_solution_strategy', 'local_search_option', 'total_cost', 'total_load'].
		"""

		print('\n\n===================================\n')
		print(f'Grid Search Solver - {search_time_min} Min per Solution')
		print('\n===================================\n\n')

		# Dictionary to collect results for each combination
		gs_solutions = {
			'first_solution_strategy': [],
			'local_search_option': [],
			'total_cost': [],
			'total_load': [],
		}

		# Iterate over all first-solution strategies
		for first_solution_strategy in (pbar_first := tqdm(Config.FIRST_SOLUTION_STRATEGY)):
			pbar_first.set_description(f'FIRST SOLUTION STRATEGY: {first_solution_strategy}')

			# Iterate over all local search options
			for local_search_option in (pbar_local := tqdm(Config.LOCAL_SEARCH_OPTIONS)):
				pbar_local.set_description(f'LOCAL SEARCH OPTION: {local_search_option}')

				# Prepare default search parameters
				search_parameters = pywrapcp.DefaultRoutingSearchParameters()
				search_parameters.first_solution_strategy = (Config.FIRST_SOLUTION_STRATEGY[first_solution_strategy])

				# If a local search metaheuristic is specified, set it and the time limit
				if local_search_option != 'NONE':
					search_parameters.local_search_metaheuristic = (Config.LOCAL_SEARCH_OPTIONS[local_search_option])
					search_parameters.time_limit.seconds = int(search_time_min * 60)
				else:
					search_parameters.solution_limit = 1

				# No logging.
				search_parameters.log_search = False

				# Solve the problem with current parameters
				self.solution = self.routing.SolveWithParameters(search_parameters)

				# Record which parameters we used
				gs_solutions['first_solution_strategy'].append(first_solution_strategy)
				gs_solutions['local_search_option'].append(local_search_option)

				# If a solution was found, compute cost and load; otherwise record None
				if self.solution:

					total_cost, total_load = self.get_total_cost()

					gs_solutions['total_cost'].append(total_cost)
					gs_solutions['total_load'].append(total_load)

				else:

					gs_solutions['total_cost'].append(None)
					gs_solutions['total_load'].append(None)

		# Convert results dictionary to a DataFrame and sort by ascending total_cost
		df_gs_solutions = pd.DataFrame(gs_solutions)
		df_gs_solutions = df_gs_solutions.sort_values('total_cost').reset_index(drop=True)

		return df_gs_solutions

	def final_solve(self, first_solution_strategy='PATH_CHEAPEST_ARC', local_search_option='GUIDED_LOCAL_SEARCH', log_search=Config.LOG_SEARCH, search_time_min=Config.FINAL_TIME_LIM_MIN):

		"""
		Perform the final solve with specified solver parameters.

		Args:
			first_solution_strategy (str): Key for FIRST_SOLUTION_STRATEGY mapping in config.
			local_search_option (str): Key for LOCAL_SEARCH_OPTIONS mapping in config.
			log_search (bool): Whether to log the search process.
			search_time_min (float): Time limit in minutes for local search.

		Returns:
			bool: True if a solution was found, False otherwise.
		"""

		print('\n\n===================================\n')
		print(f'Final Solver - {first_solution_strategy} - {local_search_option} - {search_time_min} Min')
		print('\n===================================\n\n')

		# Initialize search parameters
		search_parameters = pywrapcp.DefaultRoutingSearchParameters()
		search_parameters.first_solution_strategy = (Config.FIRST_SOLUTION_STRATEGY[first_solution_strategy])

		# If a local search option is provided, set the metaheuristic and time limit
		if local_search_option != 'NONE':
			search_parameters.local_search_metaheuristic = (Config.LOCAL_SEARCH_OPTIONS[local_search_option])
			search_parameters.time_limit.seconds = int(search_time_min * 60)
		else:
			search_parameters.solution_limit = 1
			
		search_parameters.log_search = log_search

		# Execute the solver with the configured parameters
		self.solution = self.routing.SolveWithParameters(search_parameters)

		# Return True if a solution exists, else False
		return self.solution is not None

	def get_total_cost(self):

		"""
		Compute the total travel cost and total load (sum of demands) over all used vehicles.

		Returns:
			(total_cost, total_load) if a solution exists; otherwise (None, None).
		"""

		if self.solution == None:
			return None, None

		total_cost = 0
		total_load = 0

		# Iterate over each vehicle to accumulate cost and load
		for vehicle_id in self.vehicle_ids:

			# Skip vehicles not used in the solution
			if not self.routing.IsVehicleUsed(self.solution, vehicle_id):
				continue

			index = self.routing.Start(vehicle_id)

			route_cost = 0
			route_load = 0

			# Traverse the route until we reach the end node
			while not self.routing.IsEnd(index):

				node_index = self.manager.IndexToNode(index)

				route_load += self.node_demands[node_index]

				previous_index = index
				index = self.solution.Value(self.routing.NextVar(index))
				route_cost += self.routing.GetArcCostForVehicle(previous_index, index, vehicle_id)

			total_cost += route_cost
			total_load += route_load

		return total_cost, total_load


	def get_routes(self):

		"""
		Extract detailed route information for each vehicle from the solution.

		Returns:
			list of dicts, each containing:
				- 'vehicle_id': ID of the vehicle.
				- 'node_id': List of node indices visited in order (including depot start/end).
				- 'cost': List of incremental costs between consecutive nodes.
				- 'load': List of loads (demand picked up) at each visited node.
			If no solution is present, returns (None, None).
		"""

		if self.solution == None:
				return None, None

		self.routes = []

		# Iterate through each vehicle to build its route
		for vehicle_id in self.vehicle_ids:

			if not self.routing.IsVehicleUsed(self.solution, vehicle_id):
				continue

			index = self.routing.Start(vehicle_id)

			route = {
				'vehicle_id': vehicle_id,
				'node_id': [self.manager.IndexToNode(index)], # Start at depot
				'cost': [0], # No cost to begin at depot
				'load': [0] # No load at the depot
			}

			# Traverse until the vehicle returns to the depot (end)
			while not self.routing.IsEnd(index):

				previous_index = index
				index = self.solution.Value(self.routing.NextVar(index))
				node_index = self.manager.IndexToNode(index)

				# Append next node visited
				route['node_id'].append(node_index)

				# Append cost of traveling this arc
				route['cost'].append(self.routing.GetArcCostForVehicle(previous_index, index, vehicle_id))
				
				# Append demand/load at the newly visited node
				route['load'].append(int(self.node_demands[node_index]))

			self.routes.append(route)

		return self.routes

if __name__ == '__main__':

	"""
	Script entry point. Parses command-line arguments, reads input matrices/configuration,
	initializes the VehicleRoutingSolver, and runs the final solver.
	Mainly used in order to run this in a subprocess so the output logging could be parsed while solving.
	"""

	parser = argparse.ArgumentParser(
		description='Solve a capacitated vehicle routing problem using OR-Tools.'
	)
	parser.add_argument(
		'--params',
		help='JSON-encoded solver parameters',
		required=True
	)
	args = parser.parse_args()

	# Load parameters from JSON string
	params = json.loads(args.params)

	# Read the cost (duration) matrix from an HDF5 file, removing any error indices
	with tables.open_file(params['cost_matrix_path'], mode='r') as h5file:

		duration_matrix = h5file.root.car_duration_matrix[:] # NxN duration matrix
		error_idx = h5file.root.car_error_idx[:] # Indices to exclude

		# Remove rows and columns corresponding to erroneous nodes
		duration_matrix = np.delete(duration_matrix, error_idx, axis=0)
		duration_matrix = np.delete(duration_matrix, error_idx, axis=1)

	# Read routing configuration (origins, capacities, destinations, demands) from JSON
	with open(params['routing_config_path'], 'r') as f:
		routing_config = json.load(f)

	# Instantiate the solver with the provided matrices and configuration
	vrs = VehicleRoutingSolver(
		duration_matrix,
		routing_config['vehicle_origin_idx'],
		routing_config['stops_per_tour'],
		routing_config['vehicle_duration'],
		routing_config['service_time'],
		routing_config['destination_idx'],
		routing_config['destination_demands'],
	)

	vrs.final_solve(
		first_solution_strategy=params['first_solution_strategy'],
		local_search_option=params['local_search_option'],
		log_search=True,
		search_time_min=params['search_time_min']
	)