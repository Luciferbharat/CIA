import json
import os

class CompetitorGraph:
    def __init__(self, memory_dir="data/insights"):
        self.memory_dir = memory_dir
        self.graph_file = os.path.join(self.memory_dir, "competitor_graph.json")
        self.graph = self._load()

    def _load(self):
        if os.path.exists(self.graph_file):
            try:
                with open(self.graph_file, "r") as f:
                    return json.load(f)
            except:
                return {}
        return {}

    def _save(self):
        with open(self.graph_file, "w") as f:
            json.dump(self.graph, f, indent=4)

    def map_relationship(self, brand_a, brand_b, therapy_area):
        """
        Records that brand_a and brand_b are competing in a therapy_area.
        """
        if not brand_a or not brand_b: return
        
        pair = tuple(sorted([brand_a, brand_b]))
        pair_key = f"{pair[0]} v {pair[1]}"
        
        if pair_key not in self.graph:
            self.graph[pair_key] = {
                "competing_areas": [],
                "intensity": 0
            }
        
        if therapy_area not in self.graph[pair_key]["competing_areas"]:
            self.graph[pair_key]["competing_areas"].append(therapy_area)
            self.graph[pair_key]["intensity"] += 1
            
        self._save()

    def get_competitors(self, brand_name):
        competitors = {}
        for key, data in self.graph.items():
            if brand_name in key:
                parts = key.split(" v ")
                other = parts[1] if parts[0] == brand_name else parts[0]
                competitors[other] = data
        return competitors

competitor_graph = CompetitorGraph()
