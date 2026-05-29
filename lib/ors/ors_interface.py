
import tables
import requests
import openrouteservice
import traceback

import numpy as np

from timeit import default_timer as timer
from datetime import timedelta

ORS_URL = 'http://localhost:8082/ors'

def check_health():

	headers = {
		'Accept': 'application/json, application/geo+json, application/gpx+xml, img/png; charset=utf-8',
		'Content-Type': 'application/json; charset=utf-8'
	}

	try:

		r = requests.get(
			ORS_URL + '/v2/health',
			headers=headers
		).json()

		if r['status'] == 'ready':
			return True
		else:
			return False

	except:

		return False

def get_directions(coords, profile='driving-car', maximum_search_radius=200):

	headers = {
		'Accept': 'application/json, application/geo+json, application/gpx+xml, img/png; charset=utf-8',
		'Content-Type': 'application/json; charset=utf-8'
	}

	body = {
		'coordinates': coords,
		'format': 'geojson',
		'radiuses': maximum_search_radius,
		'preference': 'fastest',
		'optimized': False,
		'continue_straight': False,
		'options': {'avoid_features': []},
		'geometry': True,
		'instructions': False
	}

	r = requests.post(
		ORS_URL + f'/v2/directions/{profile}/geojson',
		json=body,
		headers=headers
	).json()

	if 'error' in r:
		print('\n')
		print(r)
		print('\n')

		return None, None, None

	# duration = r['features'][0]['properties']['summary']['duration']
	# distance = r['features'][0]['properties']['summary']['distance']
	# geometry = r['features'][0]['geometry']

	duration = r.get('features', [{}])[0].get('properties', {}).get('summary', {}).get('duration', None)
	distance = r.get('features', [{}])[0].get('properties', {}).get('summary', {}).get('distance', None)
	geometry = r.get('features', [{}])[0].get('geometry', None)

	return geometry, distance, duration

def get_cost_matrix(coords, origin_idx=None, target_idx=None, profile='driving-car'):

	print(f'Calculating Cost Matrix for Profile: {profile}')
	#print(f'Total Nr of Locations: {len(coords)}')
	

	headers = {
		'Accept': 'application/json, application/geo+json, application/gpx+xml, img/png; charset=utf-8',
		'Accept-Encoding': 'identity',
		'Content-Type': 'application/json; charset=utf-8'
	}

	body = {
		'locations': coords,
		'metrics': ['distance', 'duration'],
		'optimized': True,
	}

	if (origin_idx != None) & (target_idx != None):

		#print(f'Nr of Origin Locations: {len(origin_idx)}')
		#print(f'Nr of Target Locations: {len(target_idx)}\n')

		body['destinations'] = target_idx
		body['sources'] = origin_idx

	start_time = timer()

	try:

		r = requests.post(
			ORS_URL + f'/v2/matrix/{profile}',
			json=body,
			headers=headers,
		).json()

		end_time = timer()

	except:
		print('\n\nERROR in get_cost_matrix\n\n')
		print(traceback.format_exc())
		print('\n\n')

		end_time = timer()

		return np.empty(shape=(0, 0)), np.empty(shape=(0, 0)), end_time - start_time

	if 'error' in r:
		print('\n')
		print(r)
		print('\n')

		return np.empty(shape=(0, 0)), np.empty(shape=(0, 0)), end_time - start_time

	if 'durations' in r:
		duration_matrix = np.array(r['durations'], dtype=float)
	else:
		duration_matrix = np.empty(shape=(0, 0))

	if 'distances' in r:
		distance_matrix = np.array(r['distances'], dtype=float)
	else:
		distance_matrix = np.empty(shape=(0, 0))

	return duration_matrix, distance_matrix, end_time - start_time

def get_cost_matrix_wrapper(coords, chunk_size=1000):

	"""
	Compute large cost matrix by chunking coords and using ORS 'sources'/'destinations' to get only sub-blocks.

	Args:
		coords: List of [lon, lat] pairs, length n.
		chunk_size: Number of points per block.

	Returns:
		duration_matrix: np.ndarray of shape (n, n)
		distance_matrix: np.ndarray of shape (n, n)
		total_elapsed: float (sum of API call times)
	"""

	n = len(coords)
	duration_matrix = np.full((n, n), np.iinfo(np.uint32).max, dtype=np.uint32)
	distance_matrix = np.full((n, n), np.iinfo(np.uint32).max, dtype=np.uint32)
	total_elapsed = 0.0

	size = duration_matrix.size
	item_size = duration_matrix.itemsize
	total_size = (size * item_size) / (1024 * 1024 * 1024)
	total_size = '{:.3f}'.format(total_size)
	print(f'\nSize of Cost Matrices: 2 * {total_size} GB\n')

	# iterate over source and target chunks
	i_idx = [i for i in range(0, n, chunk_size)]
	j_idx = [j for j in range(0, n, chunk_size)]

	counter = 0
	for i in i_idx:
		src_idxs = list(range(i, min(i + chunk_size, n)))
		src_chunk = [coords[k] for k in src_idxs]
		for j in j_idx:

			counter += 1

			dst_idxs = list(range(j, min(j + chunk_size, n)))
			dst_chunk = [coords[k] for k in dst_idxs]

			print(f'Chunk {counter}/{len(i_idx)*len(j_idx)}: Sources {src_idxs[0]}–{src_idxs[-1]}, Targets {dst_idxs[0]}–{dst_idxs[-1]}')

			# Combined list: first sources then destinations
			combined = src_chunk + dst_chunk

			# Local indices
			s = len(src_chunk)
			sources_local = list(range(0, s))
			destinations_local = list(range(s, s + len(dst_chunk)))

			# Call API with explicit sources/destinations
			sub_dur, sub_dist, elapsed = get_cost_matrix(
				combined,
				origin_idx=sources_local,
				target_idx=destinations_local
			)
			total_elapsed += elapsed

			if sub_dur.size == 0:

				print(f'  → SUBMATRIX FAILED')
				return np.empty(shape=(0, 0)), np.empty(shape=(0, 0)), np.empty(shape=(0)), total_elapsed

			# Convert sub matrices
			sub_dur[np.isnan(sub_dur)] = np.iinfo(np.uint32).max
			sub_dur = np.ceil(sub_dur).astype(np.uint32)

			sub_dist[np.isnan(sub_dist)] = np.iinfo(np.uint32).max
			sub_dist = np.ceil(sub_dist).astype(np.uint32)

			# fill into full matrices
			for a, src in enumerate(src_idxs):
				for b, dst in enumerate(dst_idxs):

					duration_matrix[src, dst] = sub_dur[a, b]
					distance_matrix[src, dst] = sub_dist[a, b]

	nan_idx = (duration_matrix == np.iinfo(np.uint32).max).all(axis=0).nonzero()[0]

	duration_matrix = np.delete(duration_matrix, nan_idx, axis=0)
	duration_matrix = np.delete(duration_matrix, nan_idx, axis=1)

	distance_matrix = np.delete(distance_matrix, nan_idx, axis=0)
	distance_matrix = np.delete(distance_matrix, nan_idx, axis=1)

	return duration_matrix, distance_matrix, nan_idx, total_elapsed


def get_cost_matrix_wrapper_to_disk(coords, h5_path, chunk_size=1000, add_ebike_matrix=True):

	"""
	Compute large cost matrices by chunking coords and writing them to disk via PyTables,
	record rows/cols that remained all-NaN (no data) in the same HDF5 file.

	Args:
		coords: list of [lon, lat] pairs, length n.
		h5_path: path to output HDF5 file.
		chunk_size: number of points per block.

	Returns:
		total_elapsed: float (sum of API call times)

	"""

	n = len(coords)

	# Set default fill.
	default_fill = np.iinfo(np.uint32).max

	# Set up default compression.
	filters = tables.Filters(complevel=4, complib='blosc')

	# Use context manager to ensure file closure on errors
	with tables.open_file(h5_path, mode='w') as h5file:

		shape = (n, n)
		atom = tables.UInt32Atom()
		
		# Chunkshape: write in (chunk_size x chunk_size) blocks
		chunkshape = (min(chunk_size, n), min(chunk_size, n))

		# Create on-disk arrays with compression and optimized chunking
		car_duration_ds = h5file.create_carray(
			h5file.root,
			'car_duration_matrix',
			atom=atom,
			shape=shape,
			filters=filters,
			chunkshape=chunkshape
		)
		car_distance_ds = h5file.create_carray(
			h5file.root,
			'car_distance_matrix',
			atom=atom,
			shape=shape,
			filters=filters,
			chunkshape=chunkshape
		)

		# Initialize arrays to default_fill in bulk
		car_duration_ds[:] = default_fill
		car_distance_ds[:] = default_fill

		# Flags to track which rows/cols get any non-default data
		car_idx_has_data = np.zeros(n, dtype=bool)

		if add_ebike_matrix:
			ebike_duration_ds = h5file.create_carray(
				h5file.root,
				'ebike_duration_matrix',
				atom=atom,
				shape=shape,
				filters=filters,
				chunkshape=chunkshape
			)
			ebike_distance_ds = h5file.create_carray(
				h5file.root,
				'ebike_distance_matrix',
				atom=atom,
				shape=shape,
				filters=filters,
				chunkshape=chunkshape
			)

			# Initialize arrays to default_fill in bulk
			ebike_duration_ds[:] = default_fill
			ebike_distance_ds[:] = default_fill

			# Flags to track which rows/cols get any non-default data
			ebike_idx_has_data = np.zeros(n, dtype=bool)

		total_elapsed = 0.0
		i_idx = range(0, n, chunk_size)
		j_idx = range(0, n, chunk_size)
		counter = 0

		for i in i_idx:

			src_idxs = list(range(i, min(i + chunk_size, n)))
			src_chunk = [coords[k] for k in src_idxs]

			for j in j_idx:

				counter += 1

				dst_idxs = list(range(j, min(j + chunk_size, n)))
				dst_chunk = [coords[k] for k in dst_idxs]

				print(f'Chunk {counter}/{len(i_idx)*len(j_idx)}: Sources {src_idxs[0]}–{src_idxs[-1]}, Targets {dst_idxs[0]}–{dst_idxs[-1]}')

				combined = src_chunk + dst_chunk
				s = len(src_chunk)

				# Get car cost matrix
				sub_dur, sub_dist, elapsed = get_cost_matrix(
					combined,
					origin_idx=list(range(s)),
					target_idx=list(range(s, s + len(dst_chunk))),
					profile='driving-car'
				)
				total_elapsed += elapsed

				if sub_dur.size == 0:
					raise RuntimeError('Submatrix retrieval failed')
					return None

				# sanitize & convert
				sub_dur = np.where(np.isnan(sub_dur), default_fill, np.ceil(sub_dur)).astype(np.uint32)
				sub_dist = np.where(np.isnan(sub_dist), default_fill, np.ceil(sub_dist)).astype(np.uint32)

				# Write blocks directly without loading entire file
				car_duration_ds[src_idxs[0]:src_idxs[-1]+1, dst_idxs[0]:dst_idxs[-1]+1] = sub_dur
				car_distance_ds[src_idxs[0]:src_idxs[-1]+1, dst_idxs[0]:dst_idxs[-1]+1] = sub_dist

				# Update row/col data presence flags
				valid_mask = (sub_dur != default_fill) & (sub_dur != 0)
				idx_non_default = np.any(valid_mask, axis=1)
				for idx, has in zip(src_idxs, idx_non_default):
					if has:
						car_idx_has_data[idx] = True

				if add_ebike_matrix:

					sub_dur, sub_dist, elapsed = get_cost_matrix(
						combined,
						origin_idx=list(range(s)),
						target_idx=list(range(s, s + len(dst_chunk))),
						profile='cycling-electric'
					)
					total_elapsed += elapsed

					if sub_dur.size == 0:
						raise RuntimeError('Submatrix retrieval failed')
						return None

					# sanitize & convert
					sub_dur = np.where(np.isnan(sub_dur), default_fill, np.ceil(sub_dur)).astype(np.uint32)
					sub_dist = np.where(np.isnan(sub_dist), default_fill, np.ceil(sub_dist)).astype(np.uint32)

					# Write blocks directly without loading entire file
					ebike_duration_ds[src_idxs[0]:src_idxs[-1]+1, dst_idxs[0]:dst_idxs[-1]+1] = sub_dur
					ebike_distance_ds[src_idxs[0]:src_idxs[-1]+1, dst_idxs[0]:dst_idxs[-1]+1] = sub_dist

					# Update row/col data presence flags
					valid_mask = (sub_dur != default_fill) & (sub_dur != 0)
					idx_non_default = np.any(valid_mask, axis=1)
					for idx, has in zip(src_idxs, idx_non_default):
						if has:
							ebike_idx_has_data[idx] = True

		# Compute bad indices without reading full arrays
		car_error_idx = np.nonzero(~car_idx_has_data)[0].astype(np.uint32)
		h5file.create_array(h5file.root, 'car_error_idx', obj=car_error_idx)

		if add_ebike_matrix:
			ebike_error_idx = np.nonzero(~ebike_idx_has_data)[0].astype(np.uint32)
			h5file.create_array(h5file.root, 'ebike_error_idx', obj=ebike_error_idx)

	return total_elapsed