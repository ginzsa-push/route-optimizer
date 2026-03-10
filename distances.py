
class Distances:
    def __init__(self, *args, **kwargs):
        self.matrix = kwargs.get('distances', None)
        # simple memoization cache for travel-time lookups
        # key: (from_id, to_id, team_speed) -> seconds
        self._cache = {}

    def get_travel_time(self, frm, to, team_speed):
        # same from and to distance 0
        from_id = frm[0]
        to_id = to[0]

        if from_id == to_id:
            return 0.0

        key = (from_id, to_id, team_speed)
        if key in self._cache:
            return self._cache[key]

        # get from
        dist = self.matrix.get(from_id)
        if dist is None:
            self._cache[key] = -1
            return -1
        # get to
        leg = dist.get(to_id)
        if leg is None:
            self._cache[key] = -1
            return -1

        travel_time = (leg['distance'] / team_speed) * 60 * 60
        self._cache[key] = travel_time
        return travel_time
