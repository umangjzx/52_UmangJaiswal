import json
import math
import os
from typing import List, Tuple, Dict, Any
from copy import deepcopy

class DiePathOptimizer:
    """Optimizes path for visiting all dies on a wafer."""
    
    def __init__(self, tolerance: float = 1e-9):
        self.tolerance = tolerance
        
    @staticmethod
    def euclidean_distance(p1: Tuple[float, float], p2: Tuple[float, float]) -> float:
        """Calculate Euclidean distance between two points."""
        return math.hypot(p1[0] - p2[0], p1[1] - p2[1])
    
    @staticmethod
    def calculate_die_center(corners: List[List[float]]) -> Tuple[float, float]:
        """Calculate the center of a die from its four corners."""
        xs = [c[0] for c in corners]
        ys = [c[1] for c in corners]
        return (sum(xs) / 4.0, sum(ys) / 4.0)
    
    def greedy_nearest_neighbor(self, die_centers: List[Tuple[float, float]], 
                               start_pos: Tuple[float, float]) -> List[Tuple[float, float]]:
        """
        Greedy nearest neighbor algorithm that visits ALL dies.
        Uses index-based approach to avoid floating-point comparison issues.
        """
        # Make a copy of die centers with their original indices
        unvisited = [(i, center) for i, center in enumerate(die_centers)]
        current = start_pos
        path = [start_pos]
        
        while unvisited:
            # Find the nearest unvisited die
            nearest_idx = min(
                range(len(unvisited)),
                key=lambda i: self.euclidean_distance(current, unvisited[i][1])
            )
            
            # Visit this die
            _, next_die = unvisited.pop(nearest_idx)
            path.append(next_die)
            current = next_die
        
        return path
    
    def total_path_distance(self, path: List[Tuple[float, float]]) -> float:
        """Calculate total distance of the path."""
        return sum(
            self.euclidean_distance(path[i], path[i + 1])
            for i in range(len(path) - 1)
        )
    
    def two_opt(self, path: List[Tuple[float, float]]) -> List[Tuple[float, float]]:
        """
        2-opt algorithm to improve the path.
        Keeps the start position fixed.
        """
        best = path[:]
        improved = True
        
        while improved:
            improved = False
            for i in range(1, len(best) - 2):
                for j in range(i + 1, len(best)):
                    if j - i == 1:
                        continue  # Skip adjacent edges
                    
                    # Create new path by reversing segment i to j
                    new_path = best[:i] + best[i:j+1][::-1] + best[j+1:]
                    
                    # Ensure we don't modify the start
                    if new_path[0] != path[0]:
                        continue
                    
                    if self.total_path_distance(new_path) < self.total_path_distance(best):
                        best = new_path
                        improved = True
                        break
                if improved:
                    break
        
        return best
    
    def optimize_path(self, input_data: Dict[str, Any], use_2opt: bool = True) -> Dict[str, Any]:
        """Main optimization function."""
        # Extract data
        start_pos = tuple(input_data["InitialPosition"])
        velocity = input_data["StageVelocity"]
        
        # Calculate die centers
        die_centers = []
        die_info = []  # Store original die info for verification
        
        for i, die in enumerate(input_data["Dies"]):
            center = self.calculate_die_center(die["Corners"])
            die_centers.append(center)
            die_info.append({
                "index": i,
                "center": center,
                "corners": die["Corners"]
            })
        
        print(f"Processing {len(die_centers)} dies...")
        print(f"Initial position: {start_pos}")
        print(f"Stage velocity: {velocity}")
        
        # Step 1: Greedy Nearest Neighbor
        path = self.greedy_nearest_neighbor(die_centers, start_pos)
        
        # Verify all dies are visited
        visited_centers = set(path[1:])  # Exclude start position
        
        # Use tolerance for comparison
        all_visited = True
        for center in die_centers:
            found = False
            for visited in visited_centers:
                if (abs(center[0] - visited[0]) < self.tolerance and 
                    abs(center[1] - visited[1]) < self.tolerance):
                    found = True
                    break
            if not found:
                print(f"Warning: Die at {center} may not be visited!")
                all_visited = False
        
        if all_visited:
            print(f"✅ All {len(die_centers)} dies are visited")
        
        # Step 2: Optional 2-opt improvement
        if use_2opt and len(path) > 3:
            print("Applying 2-opt optimization...")
            path = self.two_opt(path)
        
        # Calculate total distance and time
        total_dist = self.total_path_distance(path)
        total_time = total_dist / velocity if velocity > 0 else 0
        
        # Format output - DO NOT ROUND, keep original precision
        # Convert tuples back to lists for JSON serialization
        formatted_path = [list(p) for p in path]
        
        return {
            "TotalTime": total_time,  # No rounding here
            "Path": formatted_path    # Keep full precision
        }


def run_test_case(input_file_path: str, output_file_path: str = None):
    """Run optimization for a single test case."""
    try:
        print("=" * 60)
        print(f"Processing: {os.path.basename(input_file_path)}")
        print("=" * 60)
        
        # Read input
        with open(input_file_path, 'r') as f:
            input_data = json.load(f)
        
        # Create optimizer
        optimizer = DiePathOptimizer()
        
        # Optimize path
        output_data = optimizer.optimize_path(input_data, use_2opt=True)
        
        # Save output
        if output_file_path is None:
            base_name = os.path.basename(input_file_path).replace('Input_', 'Output_')
            output_file_path = base_name
        
        with open(output_file_path, 'w') as f:
            json.dump(output_data, f, indent=4)
        
        print(f"✅ Results saved to: {output_file_path}")
        print(f"Total time: {output_data['TotalTime']} seconds")
        print(f"Path length: {len(output_data['Path'])} points")
        
        # Show path summary
        print("\nPath summary (first 5 and last 5 points):")
        path_points = output_data["Path"]
        for i, point in enumerate(path_points[:5]):
            print(f"  {i}: {point}")
        
        if len(path_points) > 10:
            print(f"  ...")
            for i, point in enumerate(path_points[-5:], start=len(path_points)-5):
                print(f"  {i}: {point}")
        
        print()
        return output_data
        
    except FileNotFoundError:
        print(f"❌ Error: Input file not found at {input_file_path}")
    except KeyError as e:
        print(f"❌ Error: Missing key in input data: {e}")
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()


def process_all_test_cases():
    """Process all provided test cases."""
    # Define test cases (adjust paths as needed)
    test_cases = [
        {
            "input": r"C:\Users\kla_user\Downloads\Software_Workshop_Day1\Day1\TestCases\Milestone1\Input_Milestone1_Testcase1.json",
            "output": "Output_Milestone1_Testcase1.json"
        },
        {
            "input": r"C:\Users\kla_user\Downloads\Software_Workshop_Day1\Day1\TestCases\Milestone1\Input_Milestone1_Testcase2.json",
            "output": "Output_Milestone1_Testcase2.json"
        },
        {
            "input": r"C:\Users\kla_user\Downloads\Software_Workshop_Day1\Day1\TestCases\Milestone1\Input_Milestone1_Testcase3.json",
            "output": "Output_Milestone1_Testcase3.json"
        },
        {
            "input": r"C:\Users\kla_user\Downloads\Software_Workshop_Day1\Day1\TestCases\Milestone1\Input_Milestone1_Testcase4.json",
            "output": "Output_Milestone1_Testcase4.json"
        }
    ]
    
    all_results = {}
    
    for test_case in test_cases:
        result = run_test_case(test_case["input"], test_case["output"])
        if result:
            all_results[os.path.basename(test_case["input"])] = result
    
    return all_results


if __name__ == "__main__":
    # Option 1: Process all test cases
    print("Starting wafer die path optimization...")
    print("=" * 60)
    
    results = process_all_test_cases()
    
    print("\n" + "=" * 60)
    print("All test cases completed!")
    print("=" * 60)
