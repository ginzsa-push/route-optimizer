import asyncio
import logging
import sys
import collections

from model import Solution
from validation import validate_solution
from fitness import calculate_fitness
from candidates import create_canditate_list, build_solution_candidate
from neighbourhood import collect_solution_neighbours, collect_solution_neighbours_async
from distances import Distances


logger = logging.getLogger()
logger.level = logging.INFO
stream_handler = logging.StreamHandler(sys.stdout)
logger.addHandler(stream_handler)

class Optimizer:
    def __init__(self, *args, **kwargs):
        self.distances = Distances(distances=kwargs.get('matrix'))
        self.jobs = kwargs.get('jobs')
        self.teams = kwargs.get('teams')
        self.config = kwargs.get('config')
        self.depos = kwargs.get('depos')

    def optimize(self):
        logger.info('optimizing ...')
        tabu_queue = collections.deque([], self.config['tabu_size']) # queue size
        best_solution = Solution(self.jobs, self.teams)
        
        # candidates
        candidate_store = create_canditate_list(self.config, self.distances, best_solution)
        logger.info('candidate list created ... {}'.format(candidate_store.size()))

        # once we get the candidate list, build a solution with a jobs sequence
        build_solution_candidate(candidate_store, best_solution)
        self.manipulate_solution(best_solution)

        best_fitness = self.evaluate(best_solution)
        logger.info('original fitness: {}'.format(best_fitness))

        current_solution = best_solution

        # loop through n iterations
        for n in range(0, self.config['iterations']):
            logger.info('iteration no: {}'.format(n))

            # get current solution neighbours (pass tabu set)
            neighbourhood = collect_solution_neighbours(current_solution, set(tabu_queue))

            logger.info('neighbour solutions no: {}'.format(len(neighbourhood)))

            # loop through solution candidates and evaluate fitness
            best_in_iteration = - sys.float_info.max
            for neighbour_solution in neighbourhood:

                # best solution remains
                f = self.evaluate(neighbour_solution)
                if f >= best_in_iteration:
                    best_in_iteration = f
                    current_solution = neighbour_solution

                if f > best_fitness:
                    best_solution = neighbour_solution
                    best_fitness = f
                    logger.info('better: {}'.format(best_fitness))

            logger.info('best in iteration neghbourhood is: {}'.format(best_in_iteration))

            # tabu list
            tabu_queue.extendleft(current_solution.affected_jobs)
            # reapair solution
            current_solution = self.repair_solution(current_solution)

        logger.info('best: {}'.format(best_fitness))
        return { 'solution': best_solution, 'fitness': best_fitness}

    async def optimize_async(self):
        """
        Asynchronous variant of optimize.

        This keeps the public synchronous API intact while allowing callers
        that are already using asyncio to offload neighbourhood generation
        and fitness evaluation to worker threads, improving overall
        throughput where multiple optimisations are run concurrently.
        """
        logger.info('optimizing ... (async)')
        tabu_queue = collections.deque([], self.config['tabu_size'])
        best_solution = Solution(self.jobs, self.teams)

        candidate_store = create_canditate_list(self.config, self.distances, best_solution)
        logger.info('candidate list created ... {}'.format(candidate_store.size()))

        build_solution_candidate(candidate_store, best_solution)
        self.manipulate_solution(best_solution)

        best_fitness = self.evaluate(best_solution)
        logger.info('original fitness: {}'.format(best_fitness))

        current_solution = best_solution
        loop = asyncio.get_running_loop()

        for n in range(0, self.config['iterations']):
            logger.info('iteration no: {} (async)'.format(n))

            neighbourhood = await collect_solution_neighbours_async(current_solution, set(tabu_queue))
            logger.info('neighbour solutions no: {}'.format(len(neighbourhood)))

            if not neighbourhood:
                break

            # evaluate neighbours concurrently in the default thread pool
            tasks = [loop.run_in_executor(None, self.evaluate, neighbour_solution) for neighbour_solution in neighbourhood]
            fitness_values = await asyncio.gather(*tasks)

            best_in_iteration = -sys.float_info.max
            for neighbour_solution, f in zip(neighbourhood, fitness_values):
                if f >= best_in_iteration:
                    best_in_iteration = f
                    current_solution = neighbour_solution

                if f > best_fitness:
                    best_solution = neighbour_solution
                    best_fitness = f
                    logger.info('better: {}'.format(best_fitness))

            logger.info('best in iteration neghbourhood is: {}'.format(best_in_iteration))

            tabu_queue.extendleft(current_solution.affected_jobs)
            current_solution = self.repair_solution(current_solution)

        logger.info('best (async): {}'.format(best_fitness))
        return {'solution': best_solution, 'fitness': best_fitness}

    '''
    return solution fitness
    '''
    def evaluate(self, solution):
        valid = validate_solution(self.distances, solution)
        if not valid:
            return - sys.float_info.max

        return calculate_fitness(self.config, self.distances, solution)

    '''
    repair the unfulfilled in solutions
    '''
    def repair_solution(self, solution):
        cloned_solution = solution.clone() # no stats in it
        jobs_fulfilled = cloned_solution.collect_all_jobs()

        # flatten fulfilled jobs into a set for O(1) membership checks
        fulfilled_set = set()
        for team_jobs in jobs_fulfilled:
            for job in team_jobs:
                fulfilled_set.add(job)

        # keep a local set of unfulfilled keys to avoid repeated .keys() calls
        unfulfilled_keys = set(cloned_solution.unfulfilled.keys())

        for job in self.jobs:
            job_key = job[0]
            if job not in fulfilled_set and job_key not in unfulfilled_keys:
                cloned_solution.unfulfilled[job_key] = job[1]
                unfulfilled_keys.add(job_key)
            elif job in fulfilled_set and job_key in unfulfilled_keys:
                del cloned_solution.unfulfilled[job_key]
                unfulfilled_keys.remove(job_key)
        
        return cloned_solution

    '''
    manipulate solution
    '''
    def manipulate_solution(self, solution, pos=0):
        logger.info('manipulate solution')
        for team in solution.teams:
            job_seq = solution.get_job_seq_at(team.id).jobs_seq
            if job_seq.start is None:
                job_seq.start = self.default_depot
            else:
                job_seq.start = team.start_depo

            if team.allowed_end_depot == None or len(team.allowed_end_depot) == 0:
                job_seq.end = self.default_depot
            else:
                if len(job_seq.jobs) == 0:
                    last  = job_seq.start
                else:
                    last = job_seq.jobs[pos]
                
                job_seq.end = self.my_near_depo(last, team.allowed_end_depot)
                    
    def my_near_depo(self, service_point, allowed_end_depos):
        if allowed_end_depos is not None:
            allawed_depos = [x for x in self.depos if x not in allowed_end_depos]
        else:
            allawed_depos = self.depos
        
        if len(allawed_depos) == 1:
            return allawed_depos[0]

        near_depo_dist = None
        for depo in allawed_depos:
            time_to_depo = self.distances.get_travel_time(service_point, depo)
            if near_depo_dist is None or time_to_depo < near_depo_dist[1]:
                near_depo_dist = (depo, time_to_depo)

        return near_depo_dist[0]



