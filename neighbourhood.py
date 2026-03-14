from ast import arguments
import asyncio
import logging

from model import SwapInSameSequenceNeighbourhood
from model import ShiftInSameSequenceNeighbourhood
from model import RemoveSolutionNeighbourhood
from model import InsertUnusedNeighbourhood
from model import ReplaceWithUnusedNeighbourhood

import datetime


logger = logging.getLogger()

def swap_in_same_sequence_v2(solution, tabu_set, width_a, width_b, sample_freq):
    neighbourhood = SwapInSameSequenceNeighbourhood(width_a, width_b, sample_freq)
    #rs = neighbourhood.generate_neighbourhood(solution, list(tabu_set))
    rs = generate_neighbourhood(neighbourhood, solution, list(tabu_set))
    return rs

def shift_in_the_same_sequence_v2(solution, tabu_set, width, sample_freq):
    neighbourhood = ShiftInSameSequenceNeighbourhood(width, sample_freq)
    #rs = neighbourhood.generate_neighbourhood(solution, list(tabu_set))
    rs = generate_neighbourhood(neighbourhood, solution, list(tabu_set))
    return rs

def remove_solution_neighbourhood_v2(solution, tabu_set):
    neighbourhood = RemoveSolutionNeighbourhood(1.)
    #rs = neighbourhood.generate_neighbourhood(solution, tabu_set)
    rs = generate_neighbourhood(neighbourhood, solution, tabu_set)
    return rs

def insert_unused_neighbourhood_v2(solution, tabu_set):
    neighbourhood = InsertUnusedNeighbourhood(1.)
    #rs = neighbourhood.generate_neighbourhood(solution, tabu_set)
    rs = generate_neighbourhood(neighbourhood, solution, tabu_set)
    return rs

def replace_unused_neighbourhood_v2(solution, tabu_set):
    neighbourhood = ReplaceWithUnusedNeighbourhood(1.)
    #rs = neighbourhood.generate_neighbourhood(solution, tabu_set)
    rs = generate_neighbourhood(neighbourhood, solution, tabu_set)
    return rs

'''
if time_it=True is passed, it will log the time elapsed of the neighbourhood's generation method
'''
def generate_neighbourhood(neighbourhood, solution, tabu, time_it=False):
    if time_it == False:
        return neighbourhood.generate_neighbourhood(solution, tabu)

    start = datetime.datetime.now()
    rs = neighbourhood.generate_neighbourhood(solution, tabu)
    elapsed =  datetime.datetime.now() - start
    logger.info('time elapsed for: {}: {}'.format(neighbourhood, elapsed.microseconds))
    return rs
'''
generate nighbouring solutions
'''
def collect_solution_neighbours(solution, tabu_set):
    logger.info('collect neighbours')
    freq = 1.0

    return swap_in_same_sequence_v2(solution, tabu_set, 1, 1, freq) + swap_in_same_sequence_v2(solution, tabu_set, 2, 1, freq) + swap_in_same_sequence_v2(solution, tabu_set, 2, 2, freq) + \
        shift_in_the_same_sequence_v2(solution, tabu_set, 1, freq) + shift_in_the_same_sequence_v2(solution, tabu_set, 2, freq) + shift_in_the_same_sequence_v2(solution, tabu_set, 3, freq) + \
        insert_unused_neighbourhood_v2(solution, tabu_set) + \
        remove_solution_neighbourhood_v2(solution, tabu_set) +\
        replace_unused_neighbourhood_v2(solution, tabu_set)


async def collect_solution_neighbours_async(solution, tabu_set):
    """
    Asynchronous variant of collect_solution_neighbours.

    Neighbourhood generators are independent of each other, so they can be
    created concurrently using asyncio executors. This can improve overall
    optimisation throughput when many neighbourhoods are generated.
    """
    logger.info('collect neighbours (async)')
    freq = 1.0
    loop = asyncio.get_running_loop()

    tasks = [
        loop.run_in_executor(None, swap_in_same_sequence_v2, solution, tabu_set, 1, 1, freq),
        loop.run_in_executor(None, swap_in_same_sequence_v2, solution, tabu_set, 2, 1, freq),
        loop.run_in_executor(None, swap_in_same_sequence_v2, solution, tabu_set, 2, 2, freq),
        loop.run_in_executor(None, shift_in_the_same_sequence_v2, solution, tabu_set, 1, freq),
        loop.run_in_executor(None, shift_in_the_same_sequence_v2, solution, tabu_set, 2, freq),
        loop.run_in_executor(None, shift_in_the_same_sequence_v2, solution, tabu_set, 3, freq),
        loop.run_in_executor(None, insert_unused_neighbourhood_v2, solution, tabu_set),
        loop.run_in_executor(None, remove_solution_neighbourhood_v2, solution, tabu_set),
        loop.run_in_executor(None, replace_unused_neighbourhood_v2, solution, tabu_set),
    ]

    results = await asyncio.gather(*tasks)
    merged = []
    for part in results:
        merged.extend(part)
    return merged

