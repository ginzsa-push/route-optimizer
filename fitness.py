
from travel_calculator import sum_no_items_in_jobs, calculate_total_time_in_seconds


def calculate_fitness(config, distances, solution):
    fitness = 0.0
    for team in solution.teams:
        fitness += job_fitness(config, distances, solution.get_job_seq_at(team.id).jobs_seq, team)
    return fitness


'''
calculate job fitness
'''
def job_fitness(config, distances, jobs_seq, team):
    # number of items and jobs are used both for the item term and
    # inside the total time calculation; compute them once here and
    # reuse to reduce work in hot loops.
    raw_items = sum_no_items_in_jobs(jobs_seq.jobs)
    items = min(raw_items, team.vehicle.capacity)
    jobs_len = len(jobs_seq.jobs)

    total_travel_time = calculate_total_time_in_seconds(
        distances,
        jobs_seq,
        team,
        precomputed_items=items,
        precomputed_jobs_len=jobs_len,
    )

    item_weight = config['item_weight']
    time_weight = config['time_weight']

    return (items * item_weight) - (total_travel_time * time_weight)
