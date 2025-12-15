import json
import math

def euclidean_distance(p1, p2):
    return math.sqrt((p1[0] - p2[0])**2 + (p1[1] - p2[1])**2)

def find_optimal_path(dies, start_pos, velocity):
    unvisited = dies.copy()
    current_pos = start_pos

    path = [list(start_pos)]
    total_distance = 0.0

    while unvisited:
        # Find nearest neighbor
        nearest_die = min(
            unvisited,
            key=lambda d: euclidean_distance(current_pos, d)
        )

        dist = euclidean_distance(current_pos, nearest_die)
        total_distance += dist

        path.append(list(nearest_die))
        current_pos = nearest_die
        unvisited.remove(nearest_die)

    total_time = total_distance / velocity

    result = {
        "TotalTime": round(total_time, 3), # in ms
        "Path": path # in mm
    }

    return result

# -------------------- INPUT --------------------
dies = [
    (0, 50),
    (60, 0),
    (30, 0),
    (0, 0),
    (-30, 0),
    (-60, 0)
]

initial_position = (0, 50) # in mm
velocity = 25.0 # mm/ms

# -------------------- OUTPUT --------------------
output = find_optimal_path(dies, initial_position, velocity)
print(json.dumps(output, indent=4))