from ast import arguments
import logging
import asyncio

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

'''
async version — runs all 9 neighbourhood generators concurrently via executor
'''
async def collect_solution_neighbours_async(solution, tabu_set, executor):
    logger.info('collect neighbours')
    loop = asyncio.get_running_loop()
    freq = 1.0
    tabu_list = list(tabu_set)

    tasks = [
        loop.run_in_executor(executor, swap_in_same_sequence_v2, solution, tabu_set, 1, 1, freq),
        loop.run_in_executor(executor, swap_in_same_sequence_v2, solution, tabu_set, 2, 1, freq),
        loop.run_in_executor(executor, swap_in_same_sequence_v2, solution, tabu_set, 2, 2, freq),
        loop.run_in_executor(executor, shift_in_the_same_sequence_v2, solution, tabu_set, 1, freq),
        loop.run_in_executor(executor, shift_in_the_same_sequence_v2, solution, tabu_set, 2, freq),
        loop.run_in_executor(executor, shift_in_the_same_sequence_v2, solution, tabu_set, 3, freq),
        loop.run_in_executor(executor, insert_unused_neighbourhood_v2, solution, tabu_list),
        loop.run_in_executor(executor, remove_solution_neighbourhood_v2, solution, tabu_list),
        loop.run_in_executor(executor, replace_unused_neighbourhood_v2, solution, tabu_list),
    ]

    results = await asyncio.gather(*tasks)
    neighbours = []
    for result in results:
        neighbours.extend(result)
    return neighbours

